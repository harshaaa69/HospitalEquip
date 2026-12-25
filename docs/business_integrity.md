# HospitalEquip Business Integrity Requirements

## Purpose

This document defines the application-level business rules required in addition to PostgreSQL database constraints.

## User and Access Management

- Support administrator, hospital_staff and maintenance_technician roles.
- Restrict operations according to role permissions.
- Require hospital staff to belong to an active department.
- Prevent inactive users from authenticating or performing protected operations.
- Store passwords using Argon2 hashing.
- Normalize email addresses before registration and authentication.

## Equipment Management

- Normalize equipment codes before creation and modification.
- Require valid and active equipment categories and departments.
- Validate equipment lifecycle dates.
- Enforce permitted equipment status transitions.
- Preserve historical maintenance and service records.
- Prefer decommissioning over permanent deletion of equipment with historical records.

## Service Contract Management

- Validate warranty, AMC and CMC coverage periods.
- Validate cancellation reasons and effective cancellation dates.
- Identify overlapping coverage periods according to contract type.
- Generate contract expiry and renewal reminders.

## Service Request Management

- Restrict request creation to authorized users.
- Validate equipment and reporting user eligibility.
- Enforce permitted service request status transitions.
- Require resolution details before marking a request as resolved.
- Require authorized verification before closure.
- Preserve request and assignment history.

## Technician Assignment Management

- Assign requests only to active maintenance technicians.
- Prevent multiple active assignments for the same service request.
- Validate assignment acceptance, work commencement and completion.
- Require termination reasons for reassignment and cancellation.
- Synchronize assignment and service request status within transactions.

## Preventive Maintenance Management

- Validate maintenance frequency and due dates.
- Generate recurring schedules after eligible maintenance completion.
- Prevent duplicate recurring schedules.
- Generate maintenance due and overdue notifications.
- Validate technician eligibility before assignment.

## Maintenance Record Management

- Require preventive records to reference maintenance schedules.
- Require corrective records to reference service requests.
- Ensure referenced schedules and requests belong to the same equipment.
- Validate maintenance duration, downtime and expenditure.
- Synchronize maintenance completion with the corresponding workflow.

## Equipment Status History

- Record previous and new equipment status.
- Require a meaningful reason for every status change.
- Update equipment status and insert history within the same transaction.
- Restrict unauthorized modification and deletion of historical records.

## Rule-Based Risk Assessment

- Normalize all input factors to a scale from 0 to 100.
- Apply the following project-defined weights:
  - Equipment criticality: 35 percent.
  - Breakdown frequency: 30 percent.
  - Maintenance overdue duration: 20 percent.
  - Equipment age: 15 percent.
- Calculate the weighted risk score to two decimal places.
- Classify scores below 25 as low.
- Classify scores from 25 to below 50 as medium.
- Classify scores from 50 to below 75 as high.
- Classify scores from 75 to 100 as critical.
- Define missing-data handling and factor normalization before implementation.
- Treat risk scores as administrative maintenance prioritization indicators.
- Do not represent risk scores as clinically validated failure predictions or equipment safety certifications.

## Notification Management

- Generate notifications for authorized recipients.
- Validate referenced application entities.
- Prevent duplicate notifications for the same event.
- Restrict notification access to the intended recipient.
- Maintain consistent read status and read timestamps.

## Audit Logging

- Record relevant application actions and authentication events.
- Record the acting user when available.
- Exclude passwords, password hashes, raw tokens and secret keys.
- Avoid collecting unnecessary personal or patient information.
- Restrict audit log modification and deletion.
- Preserve relevant previous and updated values.

## Authentication and Refresh Tokens

- Use access tokens with a validity of 30 minutes.
- Use refresh tokens with a validity of 30 days.
- Store only cryptographic hashes of refresh tokens.
- Rotate refresh tokens during renewal.
- Validate parent token ownership and token family consistency.
- Prevent concurrent reuse of refresh tokens.
- Detect token reuse and revoke compromised token families.
- Revoke applicable refresh tokens during logout.
- Use secure HttpOnly cookies for refresh token delivery.
- Apply appropriate CSRF protection and cookie configuration.
- Define session renewal and maximum session lifetime policies.

## Analytics and Reporting

- Calculate maintenance expenditure from validated maintenance records.
- Define consistent observation periods for equipment availability.
- Calculate MTBF using operating time and recorded failure counts.
- Calculate MTTR using recorded corrective repair durations.
- Distinguish repair duration from total equipment downtime.
- Prevent double counting of overlapping downtime periods.
- Handle missing data and zero denominators explicitly.

## Transaction Management

- Execute related multi-table operations within database transactions.
- Roll back incomplete operations when validation or persistence fails.
- Apply concurrency protection where simultaneous operations could violate business rules.

## Development and Testing

- Maintain separate development and testing databases.
- Use synthetic records for development and demonstrations.
- Do not include confidential hospital or patient records in the public repository.
- Test successful operations, invalid inputs, unauthorized access and transaction failures.
- Maintain database changes through Alembic migrations.

## Implementation Status

Database models and structural constraints have been implemented and tested.

Application-level business rules listed in this document are requirements for subsequent service, API and integration development. They must not be considered implemented until their corresponding functionality and tests are completed.
