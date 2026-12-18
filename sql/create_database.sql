-- Run as an authorised MySQL administrator; replace both placeholder passwords.
CREATE DATABASE IF NOT EXISTS hotel_management CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER IF NOT EXISTS 'hotel_user'@'localhost' IDENTIFIED BY 'REPLACE_WITH_UNIQUE_PASSWORD';
CREATE USER IF NOT EXISTS 'hotel_user'@'127.0.0.1' IDENTIFIED BY 'REPLACE_WITH_UNIQUE_PASSWORD';
GRANT SELECT, INSERT, UPDATE, DELETE, CREATE, ALTER, INDEX, REFERENCES ON hotel_management.* TO 'hotel_user'@'localhost';
GRANT SELECT, INSERT, UPDATE, DELETE, CREATE, ALTER, INDEX, REFERENCES ON hotel_management.* TO 'hotel_user'@'127.0.0.1';
