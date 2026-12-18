from datetime import date, timedelta
from decimal import Decimal
import pytest
from sqlalchemy import select
from hotel.models import AuditLog, Booking, Invoice, Notification, Room
from hotel.services import (DomainError, add_or_update_room, available_rooms, cancel_booking,
                            check_in_booking, check_out_booking, create_booking, create_staff,
                            dashboard_statistics, validate_dates)


def test_booking_is_created_with_notification_and_audit(db, actors, rooms, dates):
    start,end=dates
    booking=create_booking(db, actors[0].id, rooms[0].id, start,end,2)
    assert booking.status=='confirmed'
    assert booking.nightly_rate==Decimal('80.00')
    assert db.scalar(select(Notification).where(Notification.booking_id==booking.id)).event=='confirmation'
    assert db.scalar(select(AuditLog).where(AuditLog.action=='booking.created')) is not None


def test_double_booking_prevented_for_overlapping_stays(db, actors, rooms, dates):
    start,end=dates
    create_booking(db, actors[0].id, rooms[0].id, start,end,1)
    with pytest.raises(DomainError, match='booked'):
        create_booking(db, actors[1].id, rooms[0].id, start+timedelta(days=1),end+timedelta(days=2),1)
    assert db.scalar(select(Booking).where(Booking.customer_id==actors[1].id)) is None


def test_adjacent_dates_are_available(db, actors, rooms, dates):
    start,end=dates
    create_booking(db,actors[0].id,rooms[0].id,start,end,1)
    b=create_booking(db,actors[1].id,rooms[0].id,end,end+timedelta(days=1),1)
    assert b.check_in==end


def test_cancel_releases_room_and_logs_notification(db, actors, rooms, dates):
    start,end=dates
    b=create_booking(db,actors[0].id,rooms[0].id,start,end,1)
    cancel_booking(db,b.id,actors[0])
    assert b.status=='cancelled'
    assert not db.scalar(select(Booking).where(Booking.room_id==rooms[0].id,Booking.status=='confirmed'))
    assert create_booking(db,actors[1].id,rooms[0].id,start,end,1).status=='confirmed'


def test_only_booking_owner_may_cancel(db,actors,rooms,dates):
    b=create_booking(db,actors[0].id,rooms[0].id,*dates,1)
    with pytest.raises(DomainError,match='authorised'):
        cancel_booking(db,b.id,actors[1])
    assert db.get(Booking,b.id).status=='confirmed'


def test_staff_cannot_create_customer_booking(db,actors,rooms,dates):
    with pytest.raises(DomainError,match='Only active customers'):
        create_booking(db,actors[2].id,rooms[0].id,*dates,1)


def test_invalid_dates_and_capacity_rejected(db,actors,rooms,dates):
    start,end=dates
    with pytest.raises(DomainError,match='after'):
        validate_dates(start,start)
    with pytest.raises(DomainError,match='cannot accommodate'):
        create_booking(db,actors[0].id,rooms[0].id,start,end,3)
    with pytest.raises(DomainError,match='past'):
        create_booking(db,actors[0].id,rooms[0].id,date.today()-timedelta(days=1),end,1)


def test_available_rooms_filters_capacity_and_conflicts(db,actors,rooms,dates):
    start,end=dates
    create_booking(db,actors[0].id,rooms[0].id,start,end,2)
    assert [r.number for r in available_rooms(db,start,end,2)]==['201']
    assert available_rooms(db,start,end,5)==[]


def test_cannot_check_in_outside_window(db,actors,rooms,dates):
    b=create_booking(db,actors[0].id,rooms[0].id,*dates,1)
    with pytest.raises(DomainError,match='window'):
        check_in_booking(db,b.id,actors[2])


def test_check_in_and_check_out_generate_invoice(db,actors,rooms):
    today=date.today()
    b=create_booking(db,actors[0].id,rooms[0].id,today,today+timedelta(days=2),1)
    check_in_booking(db,b.id,actors[2])
    invoice=check_out_booking(db,b.id,actors[2],Decimal('15.50'))
    assert b.status=='checked_out'
    assert invoice.room_charges==Decimal('160.00')
    assert invoice.extra_charges==Decimal('15.50')
    assert invoice.total==Decimal('175.50')
    assert db.get(Invoice, invoice.id).booking_id==b.id
    with pytest.raises(DomainError,match='Only checked-in'):
        check_out_booking(db,b.id,actors[2])


def test_customer_cannot_check_out(db,actors,rooms):
    today=date.today()
    b=create_booking(db,actors[0].id,rooms[0].id,today,today+timedelta(days=1),1)
    with pytest.raises(DomainError,match='Staff permission'):
        check_in_booking(db,b.id,actors[0])


def test_maintenance_rooms_rejected(db,actors,rooms,dates):
    rooms[0].maintenance=True
    db.commit()
    with pytest.raises(DomainError,match='unavailable'):
        create_booking(db,actors[0].id,rooms[0].id,*dates,1)


def test_admin_can_create_room_and_staff(db,actors):
    room=add_or_update_room(db,actors[3],number='333',room_type='Suite',capacity=3,nightly_rate='150.00')
    assert db.get(Room,room.id).nightly_rate==Decimal('150.00')
    staff=create_staff(db,actors[3],name='Henry',email='henry@example.com',password_hash='dummy-hash')
    assert staff.role=='receptionist'
    with pytest.raises(DomainError,match='Administrator'):
        add_or_update_room(db,actors[0],number='444',room_type='Suite',capacity=2,nightly_rate='100')


def test_reports_include_completed_stays(db,actors,rooms):
    today=date.today()
    b=create_booking(db,actors[0].id,rooms[0].id,today,today+timedelta(days=1),1)
    check_in_booking(db,b.id,actors[3]);check_out_booking(db,b.id,actors[3])
    report=dashboard_statistics(db)
    assert report['rooms']==2
    assert report['completed_stays']==1
    assert report['invoiced_revenue']==Decimal('80.00')


def test_cannot_cancel_checked_in_booking(db,actors,rooms):
    today=date.today()
    b=create_booking(db,actors[0].id,rooms[0].id,today,today+timedelta(days=1),1)
    check_in_booking(db,b.id,actors[2])
    with pytest.raises(DomainError,match='Only confirmed'):
        cancel_booking(db,b.id,actors[0])


def test_staff_account_deactivation(db,actors):
    from hotel.services import set_staff_active
    receptionist=actors[2]
    set_staff_active(db,actors[3],receptionist.id,False)
    assert receptionist.active is False
    with pytest.raises(DomainError,match='Administrator'):
        set_staff_active(db,actors[0],receptionist.id,True)
    set_staff_active(db,actors[3],receptionist.id,True)
    assert receptionist.active is True


def test_admin_cannot_put_booked_room_in_maintenance(db,actors,rooms,dates):
    create_booking(db,actors[0].id,rooms[0].id,*dates,1)
    with pytest.raises(DomainError,match='active/future reservations'):
        add_or_update_room(db, actors[3], number='101',room_type='Standard',capacity=2,
                           nightly_rate='80',room=rooms[0],maintenance=True)


def test_today_occupancy_is_calculated(db,actors,rooms):
    today=date.today()
    create_booking(db,actors[0].id,rooms[0].id,today,today+timedelta(days=1),1)
    report=dashboard_statistics(db)
    assert report['occupied_today']==1
    assert report['occupancy_pct']==50.0


def test_console_notification_dispatch_marks_outbox_sent(db,actors,rooms,dates,capsys):
    from hotel.notifications import deliver_pending
    from hotel.models import Notification
    b=create_booking(db,actors[0].id,rooms[0].id,*dates,1)
    result=deliver_pending(db,mode='console')
    assert result=={'sent':1,'failed':0}
    assert '[DEMO EMAIL]' in capsys.readouterr().out
    assert db.scalar(select(Notification).where(Notification.booking_id==b.id)).status=='sent'


def test_missing_smtp_does_not_undo_confirmed_reservation(db,actors,rooms,dates,monkeypatch):
    from hotel.notifications import deliver_pending
    from hotel.models import Notification
    monkeypatch.delenv('SMTP_HOST',raising=False)
    b=create_booking(db,actors[0].id,rooms[0].id,*dates,1)
    result=deliver_pending(db,mode='smtp')
    assert result=={'sent':0,'failed':1}
    assert db.get(Booking,b.id).status=='confirmed'
    assert db.scalar(select(Notification).where(Notification.booking_id==b.id)).status=='failed'
