# Database Design – Equipment and Laboratory Booking System

## 1. Overview

The system uses Amazon DynamoDB as its NoSQL database to store user information, equipment and laboratory information, booking records, and booking time slots.

The database consists of four tables:

- Users
- Resources
- Bookings
- BookingSlots

All tables use the On-demand capacity mode.

## 2. Users Table

**Purpose:** Stores information about users who access the system.

| Attribute | Data Type | Description |
|---|---|---|
| userId (PK) | String | Unique identifier of the user |
| fullName | String | Full name |
| email | String | Email address |
| role | String | User role: STUDENT, LECTURER, or ADMIN |
| department | String | User's department |
| status | String | Account status |

**Partition Key:** `userId` (String)

**Sort Key:** None

## 3. Resources Table

**Purpose:** Stores information about equipment and laboratories available for booking.

| Attribute | Data Type | Description |
|---|---|---|
| resourceId (PK) | String | Unique resource identifier |
| resourceType | String | EQUIPMENT or LAB |
| name | String | Resource name |
| description | String | Resource description |
| location | String | Resource location |
| status | String | Resource availability status |
| qrCodeUrl | String | QR code image URL |
| usageCount | Number | Number of times the resource has been used |

**Partition Key:** `resourceId` (String)

**Sort Key:** None

Example resource identifiers:
- `EQUIPMENT#EQ001`
- `LAB#LAB001`

## 4. Bookings Table

**Purpose:** Stores booking information submitted by users.

| Attribute | Data Type | Description |
|---|---|---|
| bookingId (PK) | String | Unique booking identifier |
| studentId | String | ID of the user making the booking |
| resourceId | String | ID of the booked resource |
| resourceType | String | EQUIPMENT or LAB |
| startTime | String | Booking start time |
| endTime | String | Booking end time |
| status | String | Booking status |
| createdAt | String | Booking creation timestamp |
| returnDeadline | String | Expected return deadline |

**Partition Key:** `bookingId` (String)

**Sort Key:** None

### Global Secondary Indexes (GSI)

The table contains two Global Secondary Indexes:

**StudentIndex**
- Partition Key: `studentId` (String)
- Sort Key: `createdAt` (String)
- Purpose: Supports queries for bookings created by a specific student, ordered by creation time.

**StatusIndex**
- Partition Key: `status` (String)
- Sort Key: `startTime` (String)
- Purpose: Supports queries for bookings based on their status and start time.

## 5. BookingSlots Table

**Purpose:** Manages individual one-hour booking slots to prevent overlapping bookings for the same resource.

| Attribute | Data Type | Description |
|---|---|---|
| resourceId (PK) | String | ID of the equipment or laboratory |
| slotStart (SK) | String | Starting time of the booking slot |
| bookingId | String | ID of the associated booking |

**Partition Key:** `resourceId` (String)

**Sort Key:** `slotStart` (String)

### Booking Slot Mechanism

The system divides booking periods into one-hour slots.

For example, a booking from 08:00 to 10:00 reserves two slots:

- 08:00–09:00
- 09:00–10:00

Each slot is stored as a separate item in the BookingSlots table.

When a user submits a booking request, the booking handler uses a DynamoDB transaction to create the booking record and reserve all required slots atomically.

If a slot has already been reserved, the transaction fails and the system returns a conflict response.

## 6. Database Relationships

The tables are logically related as follows:

- One user can create multiple bookings.
- One resource can have multiple bookings at different times.
- One booking can reserve multiple booking slots.
- Each booking slot belongs to one resource and is associated with a booking.

These relationships are maintained through identifiers such as `userId`, `resourceId`, and `bookingId`, rather than traditional relational database foreign keys.

## 7. Summary

| Table | Partition Key | Sort Key | Main Purpose |
|---|---|---|---|
| Users | userId | None | User management |
| Resources | resourceId | None | Equipment and laboratory management |
| Bookings | bookingId | None | Booking management |
| BookingSlots | resourceId | slotStart | Time slot management |

Amazon DynamoDB provides flexible, scalable storage for the booking system. The BookingSlots table and DynamoDB transactions help prevent multiple users from reserving the same resource during overlapping time slots.

## 8. Notes Based on the Current Code

### 8.1 Index usage
- `StudentIndex` answers "show my bookings, newest first" (query by `studentId`, `ScanIndexForward=False`).
- `StatusIndex` answers "show PENDING bookings by start time", which suits the approval screen.
- GSI reads are eventually consistent, so a new booking may appear after a short delay.
- Neither current Lambda queries these indexes yet.

### 8.2 Attributes
- `booking_handler` writes `bookingId`, `studentId`, `resourceId`, `resourceType`, `startTime`, `endTime`, `status` (`PENDING`) and `createdAt`.
- `returnDeadline` is not written yet.
- `studentId` is intended to match `Users.userId`, but the code does not verify this.
- Times are stored as UTC strings (`YYYY-MM-DDTHH:MM:SSZ`), so string order equals time order.

### 8.3 How double booking is prevented
1. The booking period is split into one-hour slots.
2. One transaction puts the booking and one `BookingSlots` item per slot.
3. Each slot put has the condition `attribute_not_exists(resourceId)`. The condition is evaluated against the item with the same full key (`resourceId` + `slotStart`), so it means "this slot of this resource is not taken".
4. If any condition fails, nothing is written, including the booking.

For example, after 08:00-10:00 is booked, a request for 09:00-11:00 fails on the 09:00 slot, while 10:00-11:00 succeeds.

### 8.4 Limitations
- A transaction accepts at most 100 items, so one booking can cover at most 99 hours. Longer requests currently return HTTP 500.
- Every cancelled transaction is reported as "already booked", although it can be cancelled for other reasons (for example, a transaction conflict or throttling).
- Resource `status` is read before the transaction, so a status change made in between is not detected.
- Slots must be deleted when a booking is rejected or cancelled (not implemented yet).
