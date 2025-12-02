# DBT Properties to Snowflake Semantic Converter

🔄 Convert your dbt properties YAML files into Snowflake Cortex Analyst semantic models with one click.

## Overview

This Streamlit app automates the conversion of dbt properties files (`schema.yml` / `properties.yml`) into Snowflake Cortex Analyst semantic YAML files, enabling natural language querying of your data warehouse.

### Why This Tool?

- **Your dbt properties file already contains 80%+ of the metadata** needed for a semantic model
- **Manual conversion takes hours** — this tool does it in seconds
- **Preserves your metadata investment** — descriptions, sensitivity tags, and data types carry forward automatically

## Features

- ✅ Parse dbt properties YAML files
- ✅ Auto-detect dimensions, measures, and time dimensions
- ✅ Infer table relationships from common keys
- ✅ Preserve data governance metadata (sensitivity levels)
- ✅ Generate production-ready Cortex Analyst YAML
- ✅ One-click download

## Installation

1. Clone this repository:
   ```bash
   git clone https://github.com/YOUR_USERNAME/dbt-properties-snowflake-semantic-converter.git
   cd dbt-properties-snowflake-semantic-converter
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Run the app:
   ```bash
   streamlit run Streamlit_appDBTtoCortexAnalyst.py
   ```

## Usage

1. **Upload** your dbt properties YAML file
2. **Review** the parsed tables, columns, and inferred relationships
3. **Configure** your Snowflake database and schema settings
4. **Generate** the Cortex Analyst YAML
5. **Download** and upload to Snowflake

## Input Format

The app expects a standard [dbt properties YAML file](https://docs.getdbt.com/reference/model-properties). You can name these files `whatever_you_want.yml` and place them in your `models/` directory.

```yaml
version: 2

models:
  - name: stg_jaffle_shop__customers
    description: Customer staging table with one record per customer.
    config:
      tags: ['pii']
    columns:
      - name: customer_id
        description: Primary key of the table
        data_tests:
          - unique
          - not_null

  - name: stg_jaffle_shop__orders
    config:
      materialized: view
    columns:
      - name: order_id
        description: Primary key of the table
        data_tests:
          - unique
          - not_null
      - name: user_id
        description: Foreign key to customers
      - name: status
        data_tests:
          - accepted_values:
              values: ['placed', 'shipped', 'completed', 'return_pending', 'returned']
```

The app also supports `meta` tags for data governance:

```yaml
columns:
  - name: customer_email
    description: Customer email address
    meta:
      sensitivity: RESTRICTED
      masking_strategy: TEXT
```

For more details on dbt properties files, see the [official dbt documentation](https://docs.getdbt.com/reference/define-properties).

## Architecture

| File | Description |
|------|-------------|
| `Streamlit_appDBTtoCortexAnalyst.py` | Main Streamlit application |
| `dbt_yaml_parser.py` | Parses dbt properties YAML files |
| `cortex_analyst_generator.py` | Generates Cortex Analyst YAML output |

## License

MIT License

