"""Render two portable PNG reference views without requiring PlantUML.
The .puml files are the editable UML sources (render in any PlantUML editor).
"""
from pathlib import Path
from graphviz import Digraph
ROOT=Path(__file__).resolve().parent

g=Digraph('implementation_classes',format='png')
g.attr(rankdir='TB',dpi='155',pad='.2',bgcolor='white',splines='polyline')
g.attr('node',shape='record',style='filled',fillcolor='#f2f7f6',color='#335f60',fontname='DejaVu Sans',fontsize='10')
entities={
 'User':['id:int','name:str','email:str','role:str','active:bool'],
 'Room':['id:int','number:str','type:str','capacity:int','nightly_rate:Decimal','maintenance:bool'],
 'Booking':['id:int','customer_id:int','room_id:int','check_in:Date','check_out:Date','status:str'],
 'Invoice':['id:int','booking_id:int','room_charges:Decimal','extra_charges:Decimal','total:Decimal'],
 'Notification':['id:int','user_id:int','booking_id:int','event:str','status:str'],
 'AuditLog':['id:int','actor_id:int','action:str','details:str'],
 'hotel.services':['create_booking()','cancel_booking()','check_in_booking()','check_out_booking()','available_rooms()'],
 'hotel.web':['create_app()','@require(roles)'],
 'hotel.notifications':['deliver_pending()'],
}
for name,fields in entities.items():
 g.node(name, '{'+name+'|'+r'\l'.join(fields)+r'\l}',fillcolor='#fff2dd' if name.startswith('hotel.') else '#f2f7f6')
for a,b,label in [('User','Booking','1 : 0..*'),('Room','Booking','1 : 0..*'),('Booking','Invoice','1 : 0..1'),('Booking','Notification','1 : 0..*'),('User','AuditLog','0..1 : 0..*')]:
 g.edge(a,b,label=label,dir='none',color='#597777',fontsize='9')
for a,b in [('hotel.web','hotel.services'),('hotel.services','Booking'),('hotel.services','Room'),('hotel.services','Notification'),('hotel.notifications','Notification')]:
 g.edge(a,b,style='dashed',arrowhead='vee',color='#b18b3c')
g.render(filename=str(ROOT/'class_diagram'),cleanup=True)

u=Digraph('use_cases',format='png')
u.attr(rankdir='LR',dpi='145',splines='polyline',pad='.22')
u.attr('node',fontname='DejaVu Sans',fontsize='10')
for actor in ['Customer','Receptionist','Administrator']:
 u.node(actor,shape='box',style='rounded,filled',fillcolor='#e6eee9',color='#507975')
with u.subgraph(name='cluster_web') as cluster:
 cluster.attr(label='Enhanced Hotel Management Web Application',color='#6d958d',style='rounded')
 for node,title in [('Login','Register / Login'),('Search','Search Rooms'),('Book','Book Room'),('Availability','Check Availability'),('View','View My Bookings'),('Cancel','Cancel Booking'),('Notify','Queue Notification'),('CheckIn','Check In'),('CheckOut','Check Out'),('Invoice','Generate Invoice'),('Rooms','Manage Rooms'),('Staff','Manage Staff'),('Reports','View Reports')]:
  cluster.node(node,title,shape='ellipse',style='filled',fillcolor='#edf7f5',color='#557d78')
 for a,b in [('Book','Availability'),('Book','Notify'),('Cancel','Notify'),('CheckOut','Invoice')]:
  cluster.edge(a,b,style='dashed',label='«include»',fontsize='8')
for a,items in [('Customer',['Login','Search','Book','View','Cancel']),('Receptionist',['CheckIn','CheckOut','Invoice']),('Administrator',['Rooms','Staff','Reports'])]:
 for i in items: u.edge(a,i,dir='none')
u.render(filename=str(ROOT/'use_case_diagram'),cleanup=True)
print('Diagram PNG files rendered')
