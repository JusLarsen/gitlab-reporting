"""Constants used throughout the GitLab commit tracker."""

# API Configuration
DEFAULT_GITLAB_URL = "https://gitlab.com/api/graphql"
DEFAULT_GITLAB_API_URL = "https://gitlab.com/api/v4"

# Timeouts and Delays
HTTP_TIMEOUT_SECONDS = 30.0
API_RATE_LIMIT_DELAY = 0.1  # seconds between API calls
BATCH_PROCESSING_DELAY = 0.1  # seconds between batches

# Pagination and Batch Sizes
DEFAULT_BATCH_SIZE = 10  # users per batch
GRAPHQL_PAGE_SIZE = 100  # merge requests per page
PROJECT_PAGE_SIZE = 50  # projects per discovery page
GROUP_PAGE_SIZE = 20  # groups per discovery page
API_PAGE_SIZE = 100  # general API pagination

# Discovery Limits (to avoid timeouts)
MAX_PROJECTS_TO_ANALYZE = 20
MAX_GROUPS_TO_ANALYZE = 10

# Display and Output Limits
PREVIEW_LIMIT = 20  # items to show in previews
CONSOLE_OUTPUT_LIMIT = 10  # items to show in console outputs
CSV_BATCH_SIZE = 1000  # records to process at once

# File Processing
MAX_FILE_LINES = 2000  # maximum lines to read from files
MAX_LINE_LENGTH = 2000  # maximum character length per line

# HTTP Status Codes
HTTP_UNAUTHORIZED = 401
HTTP_FORBIDDEN = 403
HTTP_TOO_MANY_REQUESTS = 429

# Quarter Calculation
MONTHS_PER_QUARTER = 3
QUARTERS_PER_YEAR = 4
