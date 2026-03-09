# Automated Literature Review System

An automated system that performs biweekly literature reviews using Claude AI and Google Scholar, generating comprehensive PDF reports of new research papers in your field.

## Features

- 🔍 **Automated Google Scholar Search**: Searches multiple keywords related to your research topic
- 🤖 **AI-Powered Analysis**: Uses Claude AI to analyze paper relevance and extract key insights
- 📊 **Smart Filtering**: Only includes papers above a configurable relevance threshold
- 📄 **PDF Report Generation**: Creates formatted PDF reports with paper summaries and links
- 🗄️ **Duplicate Prevention**: Tracks previously reviewed papers to avoid redundancy
- ⏰ **Scheduled Execution**: Can run automatically on a biweekly schedule via cron

## Installation

### Prerequisites

- Python 3.12 or higher
- Anthropic API key (for Claude AI)
- Linux/macOS environment (for cron scheduling)

### Setup Steps

1. **Install UV** (if not already installed):
   ```bash
   curl -LsSf https://astral.sh/uv/install.sh | sh
   ```

2. **Initialize the project**:
   ```bash
   cd /home/cuyxb/literaturereview
   uv sync
   ```

3. **Configure API key**:
   ```bash
   cp .env.example .env
   # Edit .env and add your Anthropic API key
   nano .env
   ```

4. **Customize research settings**:
   Edit `config.yaml` to specify:
   - Your research topic and keywords
   - Search parameters (max results, year range)
   - Relevance threshold
   - Output preferences

## Configuration

### config.yaml

```yaml
research_context:
  topic: "Your Research Topic"
  keywords:
    - "keyword 1"
    - "keyword 2"
  description: "Detailed description of your research focus"

search:
  max_results_per_keyword: 10
  year_start: 2024
  
analysis:
  relevance_threshold: 0.7  # 0.0 to 1.0
```

See [config.yaml](config.yaml) for full configuration options.

## Usage

### Manual Execution

Run a single literature review:

```bash
uv run python main.py
```

### Automated Biweekly Reviews

Set up a cron job to run automatically every 14 days:

```bash
chmod +x setup_cron.sh
./setup_cron.sh
```

This will:
- Create a cron job that runs every 14 days at 9:00 AM
- Save execution logs to `cron.log`

To check the cron job:
```bash
crontab -l
```

To remove the cron job:
```bash
crontab -e
# Delete the line containing 'main.py'
```

## Output

### PDF Reports

Reports are saved in the `reports/` directory with filename format:
```
literature_review_YYYYMMDD_HHMMSS.pdf
```

Each report includes:
- Research context and keywords
- Executive summary
- List of relevant papers with:
  - Title, authors, year, citations
  - Google Scholar link
  - Abstract
  - AI-generated relevance analysis
  - Key findings

### Paper Database

Previously reviewed papers are stored in `data/papers.json` to prevent duplicates in future reviews.

## Project Structure

```
literaturereview/
├── main.py              # Main entry point
├── review.py            # Literature review logic
├── pdf_generator.py     # PDF report generation
├── database.py          # Paper tracking database
├── config.yaml          # Configuration file
├── .env                 # API keys (not in git)
├── .env.example         # Template for .env
├── setup_cron.sh        # Cron setup script
├── pyproject.toml       # Project dependencies
├── data/                # Database storage
│   └── papers.json      # Tracked papers
└── reports/             # Generated PDF reports
    └── literature_review_*.pdf
```

## How It Works

1. **Search Phase**: 
   - Queries Google Scholar for each keyword in your configuration
   - Filters papers by year (if specified)
   - Collects paper metadata (title, authors, abstract, citations, URL)

2. **Analysis Phase**:
   - Checks against database to identify new papers
   - Uses Claude AI to analyze each new paper's relevance
   - Generates relevance scores and summaries
   - Filters papers below the relevance threshold

3. **Report Generation**:
   - Creates a formatted PDF report
   - Includes all relevant papers sorted by relevance score
   - Adds AI-generated insights and summaries
   - Saves to the reports directory

4. **Database Update**:
   - Adds reviewed papers to the database
   - Updates last review timestamp

## Troubleshooting

### Common Issues

**Import errors when running**:
```bash
# Make sure you're using uv to run the script
uv run python main.py
```

**No papers found**:
- Check your keywords in `config.yaml`
- Lower the `relevance_threshold` in config
- Adjust `year_start` to include older papers
- Check Google Scholar rate limiting (the script includes delays)

**API errors**:
- Verify your `ANTHROPIC_API_KEY` in `.env`
- Check your Anthropic API quota/limits

**Cron job not running**:
```bash
# Check cron logs
cat cron.log

# Verify cron job exists
crontab -l

# Test manually first
cd /home/cuyxb/literaturereview && uv run python main.py
```

## Customization

### Changing Schedule

Edit the cron expression in `setup_cron.sh`:
- Current: `0 9 */14 * *` (every 14 days at 9 AM)
- Weekly: `0 9 * * 1` (every Monday at 9 AM)
- Monthly: `0 9 1 * *` (1st of each month at 9 AM)

### Adjusting Analysis

Modify prompts in [review.py](review.py#L70) to customize how Claude analyzes papers.

### PDF Formatting

Customize report layout in [pdf_generator.py](pdf_generator.py).

## License

MIT

## Contributing

Feel free to submit issues or pull requests for improvements!

## API Costs

This system uses the Anthropic Claude API. Costs depend on:
- Number of papers analyzed per run
- Token usage per analysis (typically 500-1500 tokens per paper)
- Your Anthropic pricing tier

Estimate: ~$0.01-0.05 per paper with Claude Sonnet 3.5

## Tips for Best Results

1. **Use specific keywords**: More specific = more relevant results
2. **Adjust relevance threshold**: Start at 0.7, lower if too few results
3. **Set appropriate year range**: Focus on recent papers to reduce noise
4. **Review initial results**: Run manually first to tune configuration
5. **Monitor API usage**: Check Anthropic dashboard for costs

---

**Need help?** Check the code comments or open an issue!
