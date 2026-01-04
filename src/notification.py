"""Email notification service for product availability alerts."""
import logging
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
from time import sleep
from typing import List


logger = logging.getLogger(__name__)


class EmailNotificationService:
    """Service for sending email notifications via SMTP."""
    
    def __init__(
        self,
        smtp_host: str,
        smtp_port: int,
        smtp_user: str,
        smtp_password: str,
        notification_email: str
    ):
        self.smtp_host = smtp_host
        self.smtp_port = smtp_port
        self.smtp_user = smtp_user
        self.smtp_password = smtp_password
        self.recipients = self._parse_recipients(notification_email)
        
    def _parse_recipients(self, email_string: str) -> List[str]:
        """Parse comma-separated email addresses."""
        recipients = [email.strip() for email in email_string.split(",")]
        return [email for email in recipients if email and "@" in email]
    
    def send_availability_notification(
        self,
        product_name: str,
        shop_id: str,
        item_id: str
    ) -> bool:
        """
        Send notification that a product is available.
        
        Args:
            product_name: Name of the product
            shop_id: Shopee shop ID
            item_id: Shopee item ID
            
        Returns:
            True if notification sent successfully, False otherwise
        """
        subject = f"🛍️ [Shopee Alert] {product_name} is now available!"
        body = self._format_email_body(product_name, shop_id, item_id)
        
        return self._send_email(subject, body)
    
    def send_error_notification(
        self,
        error_type: str,
        error_message: str,
        details: str = ""
    ) -> bool:
        """
        Send notification about critical system errors.
        
        Args:
            error_type: Type of error (e.g., "Login Failed", "Connection Error")
            error_message: Brief error message
            details: Additional error details
            
        Returns:
            True if notification sent successfully, False otherwise
        """
        subject = f"⚠️ [Shopee Monitor] {error_type}"
        body = self._format_error_body(error_type, error_message, details)
        
        return self._send_email(subject, body)
    
    def _format_error_body(self, error_type: str, error_message: str, details: str) -> str:
        """Format the error notification email body."""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        body = f"""⚠️ Shopee Product Monitor Alert

Error Type: {error_type}
Error: {error_message}

{details}

Action Required:
- Check the bot logs for more details
- Verify your Shopee login is still valid
- Restart the bot if necessary

---
Shopee Product Monitor
Alert generated at: {timestamp}
"""
        return body
    
    def _format_email_body(self, product_name: str, shop_id: str, item_id: str) -> str:
        """Format the email body with product details."""
        product_url = f"https://shopee.ph/product/{shop_id}/{item_id}"
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        body = f"""{product_name} is back in stock!

Shop: feralde.ph
Product: {product_name}
Link: {product_url}

Purchase now before it sells out again!

---
Monitored by Shopee Product Monitor
Checked at: {timestamp}
"""
        return body
    
    def _send_email(self, subject: str, body: str, max_retries: int = 2) -> bool:
        """
        Send email with retry logic.
        
        Args:
            subject: Email subject
            body: Email body (plain text)
            max_retries: Maximum retry attempts
            
        Returns:
            True if sent successfully, False otherwise
        """
        last_error = None
        
        for attempt in range(max_retries + 1):
            try:
                # Create message
                message = MIMEMultipart()
                message["From"] = self.smtp_user
                message["To"] = ", ".join(self.recipients)
                message["Subject"] = subject
                message.attach(MIMEText(body, "plain"))
                
                # Connect and send
                logger.debug(f"Connecting to SMTP {self.smtp_host}:{self.smtp_port}")
                
                with smtplib.SMTP(self.smtp_host, self.smtp_port, timeout=30) as server:
                    server.starttls()
                    
                    # Mask password in logs
                    masked_user = self.smtp_user[:3] + "***@" + self.smtp_user.split("@")[1] if "@" in self.smtp_user else "***"
                    logger.debug(f"Authenticating as {masked_user}")
                    
                    server.login(self.smtp_user, self.smtp_password)
                    server.sendmail(
                        self.smtp_user,
                        self.recipients,
                        message.as_string()
                    )
                
                logger.info(f"Email sent successfully to {len(self.recipients)} recipient(s)")
                return True
                
            except smtplib.SMTPAuthenticationError as e:
                logger.error(f"SMTP authentication failed: {e}")
                return False  # Don't retry auth failures
                
            except smtplib.SMTPException as e:
                last_error = e
                logger.warning(f"SMTP error on attempt {attempt + 1}: {e}")
                if attempt < max_retries:
                    sleep(5)
                    
            except Exception as e:
                last_error = e
                logger.error(f"Unexpected error sending email: {e}")
                if attempt < max_retries:
                    sleep(5)
        
        logger.error(f"Failed to send email after {max_retries + 1} attempts: {last_error}")
        return False
