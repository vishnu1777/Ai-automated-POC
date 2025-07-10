from enum import Enum

class MainLogMessages(Enum):
    # Setup messages
    ENV_SETUP_SUCCESS = "Environment setup completed successfully."
    REGION_SCENARIO_SETUP_SUCCESS = "Region and scenarios setup completed successfully."
    API_PATHS_LOADED = "API paths loaded successfully."
    SCENARIO_PATHS_SET = "Scenario paths set successfully."
    
    # Error messages
    ENV_SETUP_ERROR = "Error during environment setup: {}"
    REGION_SCENARIO_SETUP_ERROR = "Error during region and scenario setup: {}"
    API_PATHS_ERROR = "Error loading API paths: {}"
    SCENARIO_PATHS_ERROR = "Unexpected error setting scenario paths: {}"
    SCENARIO_PATHS_INPUT_ERROR = "Input error setting scenario paths: {}"
    SCENARIO_PATHS_FS_ERROR = "File system error setting scenario paths: {}"
    EXECUTION_ERROR = "Error during execution: {}"
    CASE_EXECUTION_ERROR = "Error executing case [{}] on channel [{}]: {}"
    CASE_DIRS_ERROR = "Error retrieving case directories from {}: {}"
    FILTER_CASES_ERROR = "Error filtering cases for scenario '{}': {}"
    SCENARIO_EXECUTION_ERROR = "Error executing scenario '{}': {}"
    CONFIG_ERROR = "Configuration error: {}"
    EXECUTION_MANAGER_ERROR = "Unexpected error in execution manager: {}"
    
    # Warnings
    NO_CASE_DIRS_WARNING = "⚠️ Warning: No case directories found for scenario '{}'"
    NO_CASES_SCENARIO_WARNING = "⚠️ No case directories found in scenario: {}"
    
    # Info messages
    TEST_MODE_INFO = "ℹ️ Test mode: Running scenarios sequentially (cases will run in parallel)"
    PROD_MODE_INFO = "ℹ️ Production mode: Running all scenarios in parallel (maximum {} concurrent scenarios)"
    EXECUTING_SCENARIO_INFO = "🚀 Executing scenario: {}"
    EXECUTING_CASE_COUNT_INFO = "ℹ️ Executing {} cases across {} channels using {} workers"
    NO_CASES_SELECTED_INFO = "ℹ️ No cases selected for execution in scenario: {}"
    THREAD_PREPARING_CASE = "Preparing case: [{}] in scenario: [{}] on channel: [{}]"
    THREAD_MERGED_CONFIG = "Merged config for [{}] - [{}]"
    
    # Completion messages
    CASE_EXECUTION_COMPLETE = "✅ Execution completed for case: [{}] - channel: [{}]"
    SCENARIO_COMPLETE = "✅ Completed scenario: {}"
    ALL_CASES_COMPLETE = "✅ All cases completed for scenario [{}]."
    ALL_SCENARIOS_COMPLETE = "✅ All scenario executions completed in {:.2f} seconds"
    
    # Cleanup messages
    CASE_CLEANUP = "🧹 Cleaned up config for case: [{}]"
    
    # Execution summary
    EXECUTION_SUMMARY = "\n🚀 Starting execution of {} scenarios across {} channels"
    SCENARIO_PATHS_SUMMARY = "📂 Scenario paths: {}"
    CHANNELS_SUMMARY = "📡 Channels: {}"
    SCENARIO_PROGRESS = "\n▶️ Executing scenario {}/{}: {}"
    SCENARIO_PROGRESS_COMPLETE = "✅ Completed scenario {}/{}: {}"
    
    # Error indicators
    SCENARIO_ERROR = "❌ Error in scenario {}: {}"
    CONFIG_VALUE_ERROR = "❌ Configuration error: {}"
    FILE_NOT_FOUND = "❌ File not found: {}"
    INVALID_INPUT = "❌ Invalid input: {}"
