# Capability: Notification Service

**Change:** `add-shopee-monitor`  
**Type:** New Capability

## ADDED Requirements

### Requirement: Email Notification Delivery SHALL send via Gmail SMTP

The system SHALL send email notifications via Gmail SMTP when monitored products become available.

#### Scenario: Send availability notification
**Given** a product transitions from "sold_out" to "available"  
**And** SMTP credentials are configured  
**When** the notification is triggered  
**Then** the system shall send an email to the configured recipient  
**And** include the product name in the subject line  
**And** include a direct purchase link in the email body  
**And** complete within 10 seconds

#### Scenario: Handle SMTP authentication failure
**Given** invalid SMTP credentials are configured  
**When** attempting to send a notification  
**Then** the system shall log an ERROR message  
**And** not crash the application  
**And** continue monitoring other products

#### Scenario: Retry failed email delivery
**Given** an SMTP connection fails temporarily  
**When** sending a notification  
**Then** the system shall retry up to 2 times  
**And** wait 5 seconds between retries  
**And** log the failure if all retries fail  
**And** not send duplicate emails if retry succeeds

---

### Requirement: Email Content Formatting SHALL provide clear information

The system SHALL format email notifications with clear, actionable information about product availability.

#### Scenario: Format notification email subject
**Given** a product named "VERIFIED" becomes available  
**When** formatting the email  
**Then** the subject shall be "🛍️ [Shopee Alert] VERIFIED is now available!"

#### Scenario: Include product details in body
**Given** a product becomes available  
**And** has shop_id "41735247" and item_id "40603676194"  
**When** formatting the email body  
**Then** the body shall include the product name  
**And** include the shop name "feralde.ph"  
**And** include a clickable URL to the product page  
**And** include the timestamp of detection  
**And** use plain text format for compatibility

#### Scenario: Generate correct product URL
**Given** a product with shop_id "41735247" and item_id "40603676194"  
**When** generating the purchase link  
**Then** the URL shall be "https://shopee.ph/product/41735247/40603676194"  
**And** the URL shall be valid and clickable

---

### Requirement: SMTP Configuration SHALL load from environment variables securely

The system SHALL load email service configuration from environment variables securely.

#### Scenario: Load Gmail SMTP configuration
**Given** environment variables are set:
  - `SMTP_HOST=smtp.gmail.com`
  - `SMTP_PORT=587`
  - `SMTP_USER=user@gmail.com`
  - `SMTP_PASSWORD=app_password`
  - `NOTIFICATION_EMAIL=recipient@gmail.com`  
**When** the notification service initializes  
**Then** the system shall use these credentials for SMTP  
**And** connect using TLS encryption

#### Scenario: Validate required configuration
**Given** the `SMTP_USER` environment variable is not set  
**When** the notification service initializes  
**Then** the system shall log an ERROR message  
**And** raise a configuration error  
**And** prevent the bot from starting

#### Scenario: Support alternative SMTP providers
**Given** custom SMTP configuration is provided  
**When** `SMTP_HOST` is "smtp.sendgrid.net"  
**And** `SMTP_PORT` is "465"  
**Then** the system shall use SSL instead of TLS  
**And** connect successfully to the alternative provider

---

### Requirement: Notification Rate Limiting SHALL prevent duplicate notifications

The system SHALL prevent duplicate notifications for the same availability event.

#### Scenario: Send only one notification per state change
**Given** a product becomes available at 10:00 AM  
**And** a notification is sent successfully  
**When** the next monitoring check occurs at 10:30 AM  
**And** the product is still available  
**Then** the system shall not send another notification

#### Scenario: Resend notification after re-stocking
**Given** a product was available and a notification was sent  
**And** the product becomes sold out  
**And** later the product becomes available again  
**When** the availability is detected  
**Then** the system shall send a new notification

#### Scenario: Handle notification failure without duplicate tracking
**Given** a product becomes available  
**And** sending the notification fails  
**When** the next monitoring check occurs  
**And** the product is still available  
**Then** the system shall retry sending the notification  
**And** mark as sent only after successful delivery

---

### Requirement: Email Security SHALL handle credentials securely

The system SHALL handle email credentials securely and use encrypted connections.

#### Scenario: Use TLS encryption
**Given** connecting to Gmail SMTP on port 587  
**When** establishing the SMTP connection  
**Then** the system shall initiate STARTTLS  
**And** upgrade the connection to TLS  
**And** verify the server certificate

#### Scenario: Never log credentials
**Given** SMTP authentication occurs  
**When** logging connection details  
**Then** the system shall not log the SMTP password  
**And** not log the full SMTP username  
**And** only log masked credentials like "user***@gmail.com"

#### Scenario: Load credentials from environment only
**Given** the notification service is initialized  
**When** loading SMTP credentials  
**Then** the system shall read only from environment variables  
**And** never read from configuration files  
**And** never hardcode credentials in source code

---

### Requirement: Error Handling and Resilience SHALL not impact monitoring

The system SHALL handle email delivery failures gracefully without impacting monitoring operations.

#### Scenario: Isolate notification failures
**Given** monitoring detects 3 products became available  
**And** sending notification for product 1 fails  
**When** processing remaining products  
**Then** the system shall still attempt notifications for products 2 and 3  
**And** not stop the monitoring cycle

#### Scenario: Log detailed error information
**Given** an SMTP error occurs during email sending  
**When** the error is caught  
**Then** the system shall log an ERROR message  
**And** include the error type (e.g., authentication, connection)  
**And** include the SMTP server response code  
**And** not include sensitive credential details

#### Scenario: Timeout long-running email operations
**Given** an SMTP connection hangs  
**When** 30 seconds elapse  
**Then** the system shall close the connection  
**And** log a timeout error  
**And** continue with the next notification

---

### Requirement: Multi-Recipient Support SHALL send to multiple addresses

The system SHALL support sending notifications to multiple email addresses.

#### Scenario: Send to single recipient
**Given** `NOTIFICATION_EMAIL=user@gmail.com`  
**When** a product becomes available  
**Then** the system shall send one email to user@gmail.com

#### Scenario: Send to multiple recipients
**Given** `NOTIFICATION_EMAIL=user1@gmail.com,user2@gmail.com`  
**When** a product becomes available  
**Then** the system shall send emails to both recipients  
**And** each recipient receives an individual email

#### Scenario: Validate email addresses
**Given** `NOTIFICATION_EMAIL` contains an invalid email "invalid-email"  
**When** the notification service initializes  
**Then** the system shall log a WARNING  
**And** skip the invalid address  
**And** continue with valid addresses

---

### Requirement: Notification Logging SHALL log all attempts

The system SHALL log all notification attempts for audit and debugging purposes.

#### Scenario: Log successful notification
**Given** a notification email is sent successfully  
**When** the email delivery completes  
**Then** the system shall log an INFO message  
**And** include product name, recipient email (masked), and timestamp

#### Scenario: Log failed notification with retry info
**Given** a notification fails after retries  
**When** all retry attempts are exhausted  
**Then** the system shall log an ERROR message  
**And** include product name, error details, and retry count

#### Scenario: Log notification skip
**Given** a product is available but already notified  
**When** checking if notification is needed  
**Then** the system shall log a DEBUG message  
**And** indicate notification was skipped due to recent delivery
