import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from datetime import datetime
from typing import Dict, Any, List, Union
import json
from httplib2 import Http
from tabulate import tabulate
from dotenv import load_dotenv

load_dotenv()

class EmailReporter:
    """Utility for sending test execution reports to Google Chat via email or webhook."""
    
    def __init__(
        self, 
        smtp_server: str = "smtp.gmail.com",
        smtp_port: int = 587,
        sender_email: str = None,
        sender_password: str = None,
        recipient_email: str = None,
        webhook_url: str = "https://chat.googleapis.com/v1/spaces/AAQABLqVIFE/messages?key=AIzaSyDdI0hCZtE6vySjMm-WEfRq3CPzqKqqsHI&token=xnMbW1NKe7oYlyKTdVymPCCPqKMTUSSbmwR6HsIXhmY"
    ):
        """
        Initialize the reporter with SMTP and webhook configuration.
        
        Args:
            smtp_server: SMTP server address (default: smtp.gmail.com)
            smtp_port: SMTP server port (default: 587 for TLS)
            sender_email: Email address to send from (default: from environment variable)
            sender_password: Password or app password for sender email (default: from environment variable)
            recipient_email: Email address of Google Chat or recipient (default: from environment variable)
            webhook_url: Google Chat webhook URL (default: from environment variable)
        """
        self.smtp_server = smtp_server
        self.smtp_port = smtp_port
        
        # Use provided values or get from environment
        self.sender_email = sender_email or os.environ.get("CAPI_EMAIL_SENDER")
        self.sender_password = sender_password or os.environ.get("CAPI_EMAIL_PASSWORD")
        self.recipient_email = recipient_email or os.environ.get("CAPI_EMAIL_RECIPIENT")
        
        # Google Chat webhook URL
        # The webhook URL can be provided directly or retrieved from environment variables
        # If neither is available, it will be set but will be validated before use in send_to_google_chat
        self.webhook_url =os.environ.get("CAPI_CHAT_WEBHOOK") 
        if not self.webhook_url:
            print("Warning: Google Chat webhook URL not configured. Set CAPI_CHAT_WEBHOOK environment variable or provide webhook_url parameter.")
            print("Reports will not be sent to Google Chat until a valid webhook URL is provided.")
        
    def format_html_report(self, merged_data: Dict[str, Any]) -> str:
        """
        Format the merged report data as an HTML email body.
        
        Args:
            merged_data: Dictionary containing merged report data
            
        Returns:
            HTML-formatted email body
        """
        # Extract key statistics
        scenario_names = merged_data.get('scenario_names', [])
        regions = merged_data.get('regions', set())
        overall_stats = merged_data.get('overall_stats', {})
        log_stats = merged_data.get('log_stats', {})
        test_results = merged_data.get('test_results', {})
        
        total_cases = overall_stats.get('totalCases', 0)
        passed_cases = overall_stats.get('totalPassed', 0)
        failed_cases = overall_stats.get('failedCases', 0)
        pass_percentage = overall_stats.get('passPercentage', 0)
        
        # Format HTML
        html = f"""
        <html>
        <head>
            <style>
                body {{
                    font-family: Arial, sans-serif;
                    margin: 20px;
                }}
                .header {{
                    background-color: #4285f4;
                    color: white;
                    padding: 10px;
                    text-align: center;
                    border-radius: 5px;
                }}
                .summary {{
                    margin: 15px 0;
                    padding: 10px;
                    background-color: #f8f9fa;
                    border-radius: 5px;
                }}
                .success {{
                    color: green;
                }}
                .failure {{
                    color: red;
                }}
                table {{
                    width: 100%;
                    border-collapse: collapse;
                }}
                th, td {{
                    border: 1px solid #ddd;
                    padding: 8px;
                    text-align: left;
                }}
                th {{
                    background-color: #f2f2f2;
                }}
                tr:nth-child(even) {{
                    background-color: #f9f9f9;
                }}
            </style>
        </head>
        <body>
            <div class="header">
                <h2>CAPI Test Execution Report</h2>
                <p>Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
            </div>
            
            <div class="summary">
                <h3>Test Summary</h3>
                <p><strong>Regions:</strong> {', '.join(regions)}</p>
                <p><strong>Scenarios:</strong> {', '.join(scenario_names) if scenario_names else 'None'}</p>
                <p><strong>Overall Results:</strong> {total_cases} test cases, 
                   <span class="success">{passed_cases} passed</span>, 
                   <span class="failure">{failed_cases} failed</span>, 
                   {pass_percentage:.1f}% pass rate
                </p>
                <p><strong>Logs:</strong> {log_stats.get('total', 0)} total, 
                   {log_stats.get('info', 0)} info, 
                   {log_stats.get('debug', 0)} debug, 
                   <span class="failure">{log_stats.get('error', 0)} errors</span>
                </p>
            </div>
            
            <h3>Test Results by API/Channel</h3>
            <table>
                <tr>
                    <th>API/Channel</th>
                    <th>Total Tests</th>
                    <th>Passed</th>
                    <th>Failed</th>
                    <th>Pass Rate</th>
                </tr>
        """
        
        # Add rows for each API/Channel
        for api_channel, stats in test_results.items():
            total = stats.get('total_cases', 0)
            passed = stats.get('passed_cases', 0)
            failed = stats.get('failed_cases', 0)
            pass_rate = stats.get('pass_percentage', 0)
            
            html += f"""
                <tr>
                    <td>{api_channel}</td>
                    <td>{total}</td>
                    <td class="success">{passed}</td>
                    <td class="failure">{failed}</td>
                    <td>{pass_rate:.1f}%</td>
                </tr>
            """
            
        html += """
            </table>
            
            <p style="margin-top: 20px;">
                For more details, please see the full HTML report attached or in the reports directory.
            </p>
            
            <p style="color: #777; font-size: 12px; margin-top: 30px;">
                This is an automated message from CAPI Test Framework.
            </p>
        </body>
        </html>
        """
        
        return html
    
    def create_tabular_data(self, merged_data: Dict[str, Any], region: str) -> Dict[str, List]:
        """
        Create a tabular dataset for Google Chat webhook from test results.
        
        Args:
            merged_data: Dictionary containing merged report data
            region: The region for which tests were executed
            
        Returns:
            Dictionary with tabular data for Google Chat
        """
        # Extract key statistics
        scenario_names = merged_data.get('scenario_names', [])
        overall_stats = merged_data.get('overall_stats', {})
        log_stats = merged_data.get('log_stats', {})
        test_results = merged_data.get('test_results', {})
        
        # Create a summary row for the overall execution
        total_cases = overall_stats.get('totalCases', 0)
        passed_cases = overall_stats.get('totalPassed', 0)
        failed_cases = overall_stats.get('failedCases', 0)
        pass_percentage = overall_stats.get('passPercentage', 0)
        
        # Format the current timestamp
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        # Prepare main summary data
        summary_records = {
            "Test_Start_time_in_IST": [timestamp],
            "Test_Environment": [region],
            "Scenario_Names": [", ".join(scenario_names) if scenario_names else "None"],
            "Total_Cases": [total_cases],
            "Passed_Cases": [passed_cases],
            "Failed_Cases": [failed_cases],
            "Pass_Percentage": [f"{pass_percentage:.1f}%"],
            "Total_Logs": [log_stats.get('total', 0)],
            "Error_Logs": [log_stats.get('error', 0)],
            "Jenkins_URL": ["N/A"]
        }
        
        return summary_records
    
    def create_api_details_table(self, test_results: Dict[str, Any]) -> str:
        """
        Create a separate formatted table for API/Channel details.
        
        Args:
            test_results: Dictionary containing API/Channel test results
            
        Returns:
            Formatted table string for API details
        """
        if not test_results:
            return "No API/Channel details available"
        
        # Prepare API details data
        api_data = {
            "API/Channel": [],
            "Total_Tests": [],
            "Passed": [],
            "Failed": [],
            "Pass_Rate": []
        }
        
        for api_channel, stats in test_results.items():
            api_data["API/Channel"].append(api_channel)
            api_data["Total_Tests"].append(stats.get('total_cases', 0))
            api_data["Passed"].append(stats.get('passed_cases', 0))
            api_data["Failed"].append(stats.get('failed_cases', 0))
            api_data["Pass_Rate"].append(f"{stats.get('pass_percentage', 0):.1f}%")
        
        # Create formatted table
        api_table = tabulate(api_data, headers="keys", tablefmt="github", missingval="")
        
        return api_table
    
    def create_dynamic_table(self, test_results: Dict[str, Any], merged_data: Dict[str, Any] = None, selected_env: str = None) -> List[str]:
        """
        Create a dynamic width table that matches the desired Google Chat format.
        
        Args:
            test_results: Dictionary containing API/Channel test results
            merged_data: Dictionary containing overall test data for timestamp and environment
            selected_env: Selected environment value to use instead of regions
            
        Returns:
            List of formatted table lines
        """
        if not test_results:
            return ["No API/Channel data available"]
        
        # Get timestamp and environment info
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        regions = merged_data.get('regions', set()) if merged_data else set()
        region = (', '.join(regions) if regions else "Unknown")
        # Use selected_env if provided, otherwise fall back to regions
        environment = f"capi_{selected_env}" 
        
        # Calculate maximum widths needed for each column
        max_time_width = max(len("Test Start Time"), len(timestamp))
        max_env_width = max(len("Test Environment"), len(environment))
        max_region_width = max(len("Region"), len(regions))  # Region has same value as environment
        max_api_width = max(len("API"), max(len(name) for name in test_results.keys()))
        max_total_width = max(len("Total Assertions"), max(len(str(stats.get('total_cases', 0))) for stats in test_results.values()))
        max_pass_width = max(len("Pass count"), max(len(str(stats.get('passed_cases', 0))) for stats in test_results.values()))
        max_fail_width = max(len("Failed count"), max(len(str(stats.get('failed_cases', 0))) for stats in test_results.values()))
        max_percentage_width = max(len("Pass percentage"), max(len(f"{stats.get('pass_percentage', 0):.1f}%") for stats in test_results.values()))
        max_status_width = len("Status")
        
        # Add padding for better readability  
        time_width = max_time_width + 2
        env_width = max_env_width + 2
        region_width = max_region_width + 2
        api_width = min(max_api_width + 2, 25)  # Cap at 25 chars
        total_width = max_total_width + 2
        pass_width = max_pass_width + 2
        fail_width = max_fail_width + 2
        percentage_width = max_percentage_width + 2
        status_width = max_status_width + 2
        
        table_lines = []
        
        # Create header
        header = (f"{'Test Start Time':<{time_width}}│"
                f"{'Test Environment':<{env_width}}│"
                f"{'Region':<{region_width}}│"
                f"{'API':<{api_width}}│"
                f"{'Total Assertions':^{total_width}}│"
                f"{'Pass count':^{pass_width}}│"
                f"{'Failed count':^{fail_width}}│"
                f"{'Pass percentage':^{percentage_width}}│"
                f"{'Status':^{status_width}}")
        
        # Calculate total table width for separator
        total_table_width = (time_width + env_width + region_width + api_width + total_width + 
                            pass_width + fail_width + percentage_width + status_width + 8)  # +8 for separators
        separator = "─" * total_table_width
        
        table_lines.append(header)
        table_lines.append(separator)
        
        # Add each API/Channel row
        for i, (api_name, stats) in enumerate(test_results.items()):
            total = stats.get('total_cases', 0)
            passed = stats.get('passed_cases', 0)
            failed = stats.get('failed_cases', 0)
            pass_rate = stats.get('pass_percentage', 0)
            
            # Determine status based on pass rate
            if pass_rate == 100:
                status = "✅ PASS"
            else:
                status = "❌ FAIL"
            
            # Truncate very long API names but keep them readable
            display_name = api_name.split('_')[0] if len(api_name) <= api_width-2 else api_name[:api_width-4] + ".."
            
            # For first row, show timestamp, environment, and region, for others show empty
            display_time = timestamp if i == 0 else ""
            display_env = environment if i == 0 else ""
            display_region = region if i == 0 else ""  # Region has same value as environment
            
            row = (f"{display_time:<{time_width}}│"
                f"{display_env:<{env_width}}│"
                f"{display_region:<{region_width}}│"
                f"{display_name:<{api_width}}│"
                f"{total:^{total_width}}│"
                f"{passed:^{pass_width}}│"
                f"{failed:^{fail_width}}│"
                f"{pass_rate:^{percentage_width-1}.1f}%│"
                f"{status:^{status_width}}")
            
            table_lines.append(row)
        
        return table_lines

    def send_to_google_chat(self, merged_data: Dict[str, Any], region: str,selected_env:str) -> bool:
        """
        Send test results to Google Chat using webhook with updated table format.
        
        Args:
            merged_data: Dictionary containing merged report data
            region: The region for which tests were executed
            
        Returns:
            bool: True if message was sent successfully, False otherwise
        """
        if not self.webhook_url:
            print("Error: Google Chat webhook URL not configured. Cannot send report to Google Chat.")
            print("Please set CAPI_CHAT_WEBHOOK environment variable.")
            return False
            
        try:
            # Extract key data for Google Chat formatted message
            test_results = merged_data.get('test_results', {})
                        
            # Create simple, clean message for Google Chat
            message_lines = [
                "🔹 *CAPI Test_Automation_Details* 🔹"
            ]
            
            # Add API/Channel details in the new tabular format if available
            if test_results:
                message_lines.append("```")
                
                # Create dynamic table with merged_data parameter
                table_lines = self.create_dynamic_table(test_results, merged_data,selected_env)
                message_lines.extend(table_lines)
                
                message_lines.append("```")
            
            # Join all lines with newlines
            message_text = "\n".join(message_lines)
            
            app_message = {'text': message_text}
            message_headers = {"Content-Type": "application/json; charset=UTF-8"}
            
            # Send to Google Chat
            http_obj = Http()
            response = http_obj.request(
                uri=self.webhook_url,
                method="POST",
                headers=message_headers,
                body=json.dumps(app_message),
            )
            
            status_code = response[0].status
            if status_code >= 200 and status_code < 300:
                print(f"✅ Test report sent successfully to Google Chat webhook")
                return True
            else:
                print(f"❌ Failed to send to Google Chat. Status code: {status_code}")
                return False
            
        except Exception as e:
            print(f"❌ Failed to send report to Google Chat: {str(e)}")
            return False
    
    def send_report_email(self, merged_data: Dict[str, Any]) -> bool:
        """
        Send an email report with merged test results to Google Chat.
        
        Args:
            merged_data: Dictionary containing merged report data
            
        Returns:
            bool: True if email was sent successfully, False otherwise
        """
        if not all([self.sender_email, self.sender_password, self.recipient_email]):
            print("Error: Email configuration incomplete. Cannot send report.")
            print("Please set CAPI_EMAIL_SENDER, CAPI_EMAIL_PASSWORD, and CAPI_EMAIL_RECIPIENT environment variables.")
            return False
            
        try:
            # Get region and scenarios for subject line
            regions = ', '.join(merged_data.get('regions', ['Unknown']))
            scenario_count = len(merged_data.get('scenario_names', []))
            
            # Create message
            msg = MIMEMultipart('alternative')
            msg['Subject'] = f"CAPI Test Report - {regions} - {scenario_count} scenarios - {datetime.now().strftime('%Y-%m-%d %H:%M')}"
            msg['From'] = self.sender_email
            msg['To'] = self.recipient_email
            
            # Create HTML content
            html_content = self.format_html_report(merged_data)
            msg.attach(MIMEText(html_content, 'html'))
            
            # Connect to server and send email
            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                server.starttls()  # Secure the connection
                server.login(self.sender_email, self.sender_password)
                server.send_message(msg)
                
            print(f"✅ Test report email sent successfully to {self.recipient_email}")
            return True
            
        except Exception as e:
            print(f"❌ Failed to send email report: {str(e)}")
            return False
    
    def send_report(self, merged_data: Dict[str, Any],selected_env:str, method: str = "chat") -> Dict[str, bool]:
        """
        Send test results report via email, Google Chat, or both.
        
        Args:
            merged_data: Dictionary containing merged report data
            method: Sending method - 'email', 'chat', or 'both' (default)
            
        Returns:
            Dictionary with status of each sending method attempted
        """
        result = {"email": False, "chat": False}
        regions = merged_data.get('regions', set())
        region = ', '.join(regions) if regions else "Unknown"
        
        if method in ("email", "both"):
            result["email"] = self.send_report_email(merged_data)
            
        if method in ("chat", "both"):
            # result["chat"] = self.send_to_google_chat(merged_data, region,selected_env)
            pass
        return result