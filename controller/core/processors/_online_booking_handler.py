import os
import time
from typing import Dict, Optional
from selenium.webdriver.firefox.options import Options
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.common.exceptions import WebDriverException, NoSuchElementException, TimeoutException

from utils.global_store import LocalStore
from constants.feature_constants._cc_details import card_details as card_details
from manager.logger_manager import LoggerManager

class PIOnlineBookingHandler:
    """
    Handles online booking requests for PI (Product Information) services.
    
    This class is responsible for processing online booking requests by:
    1. Extracting payment data from API responses
    2. Generating HTML forms with payment details
    3. Automating form submission using Selenium WebDriver
    4. Managing the complete payment request lifecycle
    
    Attributes:
        pi_name (str): Product Information service name
        region (str): Geographic region for the booking
        local_store (LocalStore): Storage instance for managing local data
        html_form_file_path (str): Path to the generated HTML form file
    """

    def __init__(self, pi_name: Optional[str], region: str) -> None:
        """
        Initialize the PI Online Booking Handler.
        
        Args:
            pi_name: Product Information service name (cannot be None)
            region: Geographic region for the booking
            
        Raises:
            ValueError: If pi_name is None
        """
        # if pi_name is None:
        #     raise ValueError("PI name cannot be None. A valid PI service name is required.")
        
        self.pi_name = pi_name
        self.region = region
        self.local_store = LocalStore()
        self.html_form_file_path = os.path.join(
            os.getcwd(), 
            "constants", 
            "feature_constants", 
            "Automation_Form_Post.html"
        )
        
        # Set up logging
        
        self.logger:LoggerManager = LoggerManager(self.__class__.__name__) 

    def process_online_booking_request(self, api_response: Dict, request_payload: Dict) -> None:
        """
        Process an online booking request by extracting payment data and initiating form submission.
        
        Args:
            api_response: Response from the payment API containing PaymentUrl, PICurr, PIAmt
            request_payload: Original request payload containing orderId and PgType
            
        Raises:
            KeyError: If required keys are missing from api_response or request_payload
            ValueError: If payment URL is malformed
        """
        try:
            payment_data = self._extract_payment_data(api_response, request_payload)
            self._generate_payment_form(payment_data)
            self._submit_payment_form()
            
            self.logger.log_info(f"Successfully processed online booking request for PI: {self.pi_name}")
            
        except (KeyError, ValueError) as e:
            self.logger.log_error(f"Error processing booking request: {e}")
            raise
        except Exception as e:
            self.logger.log_error(f"Unexpected error during booking request processing: {e}")
            raise

    def _extract_payment_data(self, api_response: Dict, request_payload: Dict) -> Dict:
        """
        Extract and validate payment data from API response and request payload.
        
        Args:
            api_response: API response containing payment information
            request_payload: Original request payload
            
        Returns:
            Dictionary containing extracted payment data
            
        Raises:
            KeyError: If required keys are missing
            ValueError: If payment URL is malformed
        """
        try:
            payment_url = api_response['PaymentUrl']
            if '?' not in payment_url or 'token=' not in payment_url:
                raise ValueError("Payment URL is malformed - missing required parameters")
            
            payment_data = {
                "payment_url": payment_url.split("?")[0],
                'payment_token': payment_url.split("token=")[1],
                "currency": api_response['PICurr'],
                "amount": api_response['PIAmt'],
                "order_uuid": request_payload["orderId"],
                "payment_gateway_type_id": request_payload["PgType"]
            }
            
            self.logger.log_info("Successfully extracted payment data from API response")
            return payment_data
            
        except KeyError as e:
            raise KeyError(f"Missing required key in API response or payload: {e}")
        except IndexError:
            raise ValueError("Payment URL token extraction failed - URL format is incorrect")

    def _generate_payment_form(self, payment_data: Dict) -> None:
        """
        Generate an HTML form with payment data and card details.
        
        Args:
            payment_data: Dictionary containing payment information
            
        Raises:
            IOError: If unable to write to the HTML form file
            OSError: If file path is invalid or permissions are insufficient
        """
        try:
            # Ensure directory exists
            os.makedirs(os.path.dirname(self.html_form_file_path), exist_ok=True)
            
            with open(self.html_form_file_path, 'w', encoding='utf-8') as html_file:
                self._write_html_content(html_file, payment_data)
            
            self.logger.log_info(f"Payment form generated successfully at: {self.html_form_file_path}")
            
        except (IOError, OSError) as e:
            error_msg = f"Error writing HTML form to file {self.html_form_file_path}: {e}"
            self.logger.log_error(error_msg)
            raise IOError(error_msg)

    def _write_html_content(self, html_file, payment_data: Dict) -> None:
        """
        Write HTML form content to the specified file.
        
        Args:
            html_file: File object to write HTML content to
            payment_data: Dictionary containing payment information
        """
        html_file.write("<!DOCTYPE html>\n")
        html_file.write("<html>\n")
        html_file.write("<head>\n<title>Payment Form</title>\n</head>\n")
        html_file.write("<body>\n")
        html_file.write(f"<form id='redbus_payment_form' action='{payment_data['payment_url']}' method='POST'>\n")
        
        # Write payment-specific fields
        self._write_form_field(html_file, 'token', payment_data['payment_token'])
        self._write_form_field(html_file, 'order_id', payment_data['order_uuid'])
        self._write_form_field(html_file, 'amount', payment_data['amount'])
        self._write_form_field(html_file, 'currency', payment_data['currency'])
        self._write_form_field(html_file, 'PgTypeId', payment_data['payment_gateway_type_id'])
        
        # Write card details fields
        self._write_card_details_fields(html_file)
        
        # Write additional fields
        self._write_form_field(html_file, 'UserAgent', 
                              'Mozilla/5.0 (Windows NT 6.2; WOW64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/54.0.2840.71 Safari/537.36')
        
        html_file.write("<button type='submit' name='make_payment'>Pay</button>\n")
        html_file.write("</form>\n")
        html_file.write("</body>\n")
        html_file.write("</html>\n")

    def _write_form_field(self, html_file, field_name: str, field_value: str) -> None:
        """
        Write a hidden form field to the HTML file.
        
        Args:
            html_file: File object to write to
            field_name: Name attribute of the input field
            field_value: Value attribute of the input field
        """
        html_file.write(f"<input type='hidden' name='{field_name}' value='{field_value}'>\n")

    def _write_card_details_fields(self, html_file) -> None:
        """
        Write all card-related hidden form fields to the HTML file.
        
        Args:
            html_file: File object to write to
        """
        card_fields = [
            ('card_number', card_details.card_number.value),
            ('name_on_card', card_details.name.value),
            ('card_exp_month', card_details.card_exp_month.value),
            ('card_exp_year', card_details.card_exp_year.value),
            ('security_code', card_details.security_code.value),
            ('first_name', card_details.first_name.value),
            ('last_name', card_details.last_name.value),
            ('email', card_details.email.value),
            ('phone', card_details.phone.value),
            ('bank_id', card_details.bank_id.value),
            ('bank_code', card_details.bank_code.value),
            ('offer_key', card_details.offer_key.value),
            ('DeviceSessionId', card_details.DeviceSessionId.value),
            ('Cookie', card_details.Cookie.value),
            ('PaymentMethod', card_details.PaymentMethod.value),
            ('Language', card_details.Language.value)
        ]
        
        for field_name, field_value in card_fields:
            self._write_form_field(html_file, field_name, field_value)

    def _submit_payment_form(self) -> None:
        """
        Submit the generated payment form using Selenium WebDriver.
        
        This method:
        1. Initializes Firefox WebDriver with security preferences
        2. Loads the generated HTML form
        3. Clicks the payment button
        4. Handles URL redirection
        5. Extracts transaction ID from the final URL
        6. Stores the transaction ID in local storage
        
        Raises:
            WebDriverException: If WebDriver initialization or operation fails
            NoSuchElementException: If payment button is not found
            TimeoutException: If page loading times out
        """
        firefox_driver = None
        transaction_id = ''
        
        try:
            firefox_driver = self._initialize_firefox_driver()
            transaction_id = self._execute_payment_flow(firefox_driver)
            
            self.logger.log_info("Payment form submitted successfully")
            
        except (WebDriverException, NoSuchElementException, TimeoutException) as e:
            error_msg = f"Selenium WebDriver error during form submission: {e}"
            self.logger.log_error(error_msg)
            raise WebDriverException(error_msg)
        except Exception as e:
            error_msg = f"Unexpected error during form submission: {e}"
            self.logger.log_error(error_msg)
            raise
        finally:
            if firefox_driver:
                try:
                    firefox_driver.quit()
                    self.logger.log_info("WebDriver closed successfully")
                except Exception as e:
                    self.logger.log_error(f"Error closing WebDriver: {e}")
            
            # Store transaction ID regardless of success/failure
            self.local_store.set_value("tin", transaction_id)
            self.logger.log_info(f"Transaction ID stored: {transaction_id}")

    def _initialize_firefox_driver(self) -> webdriver.Firefox:
        """
        Initialize Firefox WebDriver with appropriate options and preferences.
        
        Returns:
            Configured Firefox WebDriver instance
            
        Raises:
            WebDriverException: If WebDriver initialization fails
        """
        try:
            firefox_options = Options()
            
            # Configure security preferences for payment processing
            security_preferences = {
                "network.stricttransportsecurity.preloadlist": False,
                "security.ssl.enable_ocsp_stapling": False,
                "security.ssl.enable_ocsp_must_staple": False
            }
            
            for preference_name, preference_value in security_preferences.items():
                firefox_options.set_preference(preference_name, preference_value)
            
            driver = webdriver.Firefox(options=firefox_options)
            driver.maximize_window()
            
            self.logger.log_info("Firefox WebDriver initialized successfully")
            return driver
            
        except Exception as e:
            raise WebDriverException(f"Failed to initialize Firefox WebDriver: {e}")

    def _execute_payment_flow(self, driver: webdriver.Firefox) -> str:
        """
        Execute the complete payment flow using the WebDriver.
        
        Args:
            driver: Firefox WebDriver instance
            
        Returns:
            Transaction ID extracted from the final URL, or empty string if not found
            
        Raises:
            NoSuchElementException: If payment button is not found
            WebDriverException: If any WebDriver operation fails
        """
        try:
            # Load the HTML form
            form_url = f"file:///{self.html_form_file_path}"
            driver.get(form_url)
            driver.maximize_window()
            time.sleep(5)
            
            # Click the payment button
            payment_button = driver.find_element(By.NAME, "make_payment")
            payment_button.click()
            self.logger.log_info("Payment button clicked successfully")
            
            time.sleep(10)
            
            # Handle URL redirection
            current_url = driver.current_url
            modified_url = current_url.replace('m.redbus.my', 'www.redbus.my')
            driver.get(modified_url)
            
            # Wait for page to load completely
            time.sleep(30)
            
            # Extract transaction ID
            transaction_id = self._extract_transaction_id(modified_url)
            
            return transaction_id
            
        except NoSuchElementException:
            raise NoSuchElementException("Payment button with name 'make_payment' not found on the form")
        except Exception as e:
            raise WebDriverException(f"Error during payment flow execution: {e}")

    def _extract_transaction_id(self, url: str) -> str:
        """
        Extract transaction ID from the URL.
        
        Args:
            url: URL to extract transaction ID from
            
        Returns:
            Transaction ID if found, empty string otherwise
        """
        try:
            if "activities" in url:
                self.logger.log_info("Activities page detected - no transaction ID to extract")
                return ''
            
            if "tin=" in url:
                transaction_id = url.split("tin=")[1].split("&")[0]
                self.logger.log_info(f"Transaction ID extracted: {transaction_id}")
                return transaction_id
            else:
                self.logger.log_error("Transaction ID parameter 'tin' not found in URL")
                return ''
                
        except (IndexError, AttributeError) as e:
            self.logger.log_error(f"Error extracting transaction ID from URL: {e}")
            return ''