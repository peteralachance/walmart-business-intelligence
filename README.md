# Walmart Business Intelligence: Sales Performance and Operational Insights

### An end-to-end business intelligence project using AWS S3, Snowflake, dbt, SQL, Python, and Plotly

---

## Executive Summary

This project demonstrates the design and implementation of an end-to-end business intelligence solution for analyzing Walmart sales performance and operational factors. Raw retail data is ingested into an AWS S3 bucket, fed to Snowflake, transformed through a layered dbt architecture, modeled using dimensional and slowly changing dimension (SCD) techniques, and analyzed through a Python/Plotly presentation layer.

The analytical model supports investigation of sales performance across stores, departments, and time while also examining relationships between sales and store-associated economic and operating measures, including fuel prices, temperature, CPI, and unemployment. Store-size normalization through sales per square foot provides an additional perspective for comparing performance beyond absolute sales volume.

Beyond producing analytical results, the project emphasizes reproducibility, dimensional modeling, data quality, historical traceability, and disciplined analytical methodology. dbt tests validate model integrity and relationships, while Snowflake performs data-intensive transformations and aggregations close to the data. Python and Plotly operate as a separate presentation layer, receiving only the aggregated data required for each visualization. The completed dbt transformation layer executed successfully across all 9 models, with all 21 implemented data-quality and relationship tests passing.

---

## Quick Links

* **GitHub Repository:** https://github.com/peteralachance/walmart-business-intelligence
* **Analytical Report:** [`documentation/BI_Walmart Sales Performance - Analytical Report.pdf`](documentation/BI_Walmart%20Sales%20Performance%20-%20Analytical%20Report.pdf)
* **Python Analysis:** [`analysis/walmart_bi_analysis.py`](analysis/walmart_bi_analysis.py)
* **Snowflake SQL:** [`sql/`](sql/)
* **dbt Transformation Project:** [`dbt/`](dbt/)
* **Source Data:** [`data/`](data/)
* **Analytical Figures:** [`images/`](images/)
* **Generated Figure Output:** [`outputs/figures/`](outputs/figures/)

---

## Why This Project Matters

Business intelligence requires more than creating charts from raw data. Reliable analysis depends on transforming source data into a well-structured analytical model, preserving appropriate historical context, validating relationships between datasets, and selecting methodologies that accurately reflect the information the data can support.

This project demonstrates that complete workflow by combining cloud data warehousing, transformation engineering, dimensional modeling, data validation, and visual analytics.

The solution was designed to:

* Transform raw retail data through clearly defined Bronze, Silver, and Gold data layers.
* Create reusable analytical models using dbt and Snowflake.
* Apply Slowly Changing Dimension strategies appropriate to different types of business data.
* Preserve historical sales changes through an SCD Type 2 fact model.
* Validate model integrity through automated dbt testing.
* Compare store performance using both absolute and normalized measures.
* Examine relationships between sales and store-associated economic and operating variables without introducing unsupported geographic assumptions.
* Separate data transformation and aggregation from analytical presentation.

The result is not simply a collection of retail visualizations. It is a reproducible business intelligence architecture designed to support trustworthy analysis from source ingestion through final presentation.

---

## Architecture Overview

```text
                 Walmart Business Intelligence Pipeline

                         Source CSV Files
                  ┌──────────┼──────────┐
                  ▼          ▼          ▼
              stores.csv  department.csv  fact.csv
                  └──────────┼──────────┘
                             ▼
                         Amazon S3
                             │
                             ▼
                   Snowflake External Stage
                             │
                             ▼
                    ┌─────────────────┐
                    │     BRONZE      │
                    │   Raw Tables    │
                    └────────┬────────┘
                             │
                             ▼
                    ┌─────────────────┐
                    │     SILVER      │
                    │ dbt Staging &   │
                    │ Intermediate    │
                    │     Models      │
                    └────────┬────────┘
                             │
                             ▼
                    ┌─────────────────┐
                    │      GOLD       │
                    │ Dimensional &   │
                    │   SCD Models    │
                    └────────┬────────┘
                             │
                             ▼
                    Snowflake Aggregations
                             │
                             ▼
                    Python / Plotly
                  Analytical Presentation
```

The architecture separates source ingestion, transformation, analytical modeling, aggregation, and presentation into distinct responsibilities.

**Bronze** preserves the ingested source data. **Silver** contains dbt staging and intermediate transformations used to standardize and prepare the data. **Gold** contains the dimensional analytical models, including the SCD Type 1 dimensions and SCD Type 2 historical sales fact.

Snowflake remains responsible for storage, transformation, and analytical aggregation. Python and Plotly form a deliberately separate presentation layer rather than reproducing transformation logic outside the warehouse. This keeps computational work close to the data and allows Python to retrieve only the aggregated records required for each visualization, improving efficiency and keeping responsibilities clearly separated.

---

## Engineering Principles Demonstrated

This project emphasizes engineering and analytical practices that extend beyond producing functional SQL models or visualizations.

* **Model data for analytical use rather than querying raw sources directly.**
* **Separate ingestion, transformation, modeling, aggregation, and presentation responsibilities.**
* **Preserve historical information when business changes are analytically meaningful.**
* **Apply SCD strategies according to the behavior and purpose of the underlying data.**
* **Validate model integrity through automated testing rather than relying solely on visual inspection.**
* **Perform computationally intensive aggregation inside Snowflake and transfer only required analytical results to Python.**
* **Normalize performance measures when absolute values alone can produce misleading comparisons.**
* **Preserve store-level context for economic measures when portfolio averaging could obscure meaningful variation.**
* **Document methodological limitations rather than implying precision or geographic information the source data does not provide.**
* **Design analytical workflows that are reproducible, maintainable, and explainable.**

Together, these principles support a business intelligence solution in which the analytical results can be traced back through a tested and documented transformation architecture.

---

## Technology Stack

| Layer                    | Technology    | Purpose                                                                |
| ------------------------ | ------------- | ---------------------------------------------------------------------- |
| Cloud Storage            | AWS S3        | Stores source CSV files for ingestion                                  |
| Cloud Data Warehouse     | Snowflake     | Hosts raw, transformed, dimensional, and analytical data               |
| Transformation Framework | dbt           | Manages staging, intermediate, and mart transformations                |
| Data Modeling            | SQL / dbt     | Implements dimensional models and SCD logic                            |
| Analytical Processing    | Snowflake SQL | Performs aggregations and prepares visualization datasets              |
| Analysis                 | Python        | Executes analytical queries and prepares presentation outputs          |
| Visualization            | Plotly        | Produces interactive analytical charts and static presentation figures |
| Version Control          | Git / GitHub  | Maintains project source code and documentation                        |

---

## Repository Structure

```text
BI Walmart Data Analysis/
│
├── analysis/
│   └── walmart_bi_analysis.py
│
├── data/
│   ├── department.csv
│   ├── fact.csv
│   └── stores.csv
│
├── dbt/
│   ├── README.md
│   ├── dbt_project.yml
│   ├── macros/
│   ├── models/
│   │   ├── staging/
│   │   ├── intermediate/
│   │   └── marts/
│   ├── snapshots/
│   └── tests/
│
├── documentation/
│   └── BI_Walmart Sales Performance - Analytical Report.pdf
│
├── images/
│   └── Curated analytical figures
│
├── outputs/
│   └── figures/
│       └── README.md
│
├── sql/
│   ├── 01_environment_setup.sql
│   ├── 02_storage_integration_and_stage.sql
│   ├── 03_bronze_tables_and_load.sql
│   ├── 04_source_validation.sql
│   └── 05_model_validation.sql
│
├── .gitignore
├── LICENSE
├── README.md
└── requirements.txt
```
The repository separates warehouse setup, transformation logic, analytical code, source data, validation, formal documentation, and presentation assets into distinct components.

- **analysis/** contains the Python analytical presentation workflow that queries aggregated results from Snowflake and produces Plotly visualizations.
- **data/** contains the three source datasets used by the project.
- **dbt/** contains the complete transformation project, including staging, intermediate, and Gold-layer models, SCD Type 2 snapshot logic, macros, and automated tests.
- **documentation/** contains the completed analytical report describing methodology, findings, limitations, and business implications.
- **images/** contains the curated analytical figures used in project documentation and portfolio presentation.
- **outputs/figures/** provides the optional destination for figures generated when the Python analytical workflow is executed.
- **sql/** contains the Snowflake environment setup, S3 integration, Bronze-layer loading, source validation, and model-validation scripts.
- **requirements.txt** defines the Python dependencies required by the analytical presentation layer.

The dbt transformation project is maintained within the dbt development environment, while this repository preserves the source data, analytical presentation code, final figures, and supporting project documentation.

---

## Data Pipeline and Modeling Architecture

The project uses a layered Bronze–Silver–Gold architecture to progressively transform source data into tested, analytics-ready business models.

### 1. Source Data and Cloud Ingestion

Three CSV source files form the foundation of the project:

* `stores.csv`
* `department.csv`
* `fact.csv`

The files are stored in Amazon S3 and exposed to Snowflake through a secure external stage. They are then loaded into raw Snowflake tables within the Bronze layer.

The Bronze layer preserves the source data in its ingested form and establishes a reproducible starting point for downstream transformation.

### 2. Silver Layer — Staging and Intermediate Models

dbt transforms the raw source tables into standardized staging models and then into intermediate models within the Silver layer.

The staging layer provides consistent naming, typing, and preparation of source fields. Intermediate models organize transformation logic required by downstream dimensional models while preventing complex business logic from being embedded directly in final analytical tables.

This separation improves readability, maintainability, and lineage across the transformation workflow.

### 3. Gold Layer — Dimensional Models

The Gold layer contains the business-facing analytical models produced by dbt.

The dimensional architecture includes:

* Two SCD Type 1 dimensions
* One SCD Type 2 historical sales fact
* Date-based analytical relationships supporting time-series analysis

SCD Type 1 behavior is used where retaining prior attribute values is not analytically necessary. The SCD Type 2 fact model preserves historical versions of changing sales records through effective and expiration timestamps, allowing changes to be retained rather than overwritten.

This behavior was explicitly validated by modifying a test sales value and confirming that both the prior and current versions remained represented in the historical model.

### 4. Data Quality and Relationship Testing

dbt tests are integrated into the transformation workflow to validate model quality and relational integrity.

Testing includes:

* Primary-key uniqueness
* Required-field completeness
* Referential relationships
* Dimensional model integrity
* Fact-to-dimension relationships
* Historical SCD behavior

The completed transformation workflow passed all implemented dbt tests, providing automated evidence that the analytical models conform to their expected structural relationships.

### 5. Analytical Aggregation

Analytical queries are executed within Snowflake rather than transferring large detailed datasets into Python.

Snowflake performs the filtering, grouping, calculations, and aggregation required for each analytical question. Only the resulting visualization-level dataset is returned to Python.

This architecture reduces unnecessary data movement, improves efficiency, and keeps data-intensive processing within the cloud data warehouse designed to perform it.

### 6. Python / Plotly Presentation Layer

Python and Plotly form a deliberately separate analytical presentation layer.

The Python workflow queries the Gold-layer models and Snowflake-generated aggregates required for each visualization, then uses Plotly to create the project's analytical figures.

This separation allows each technology to perform the role for which it is best suited:

* **Snowflake and dbt** manage transformation, modeling, testing, and aggregation.
* **Python** coordinates analytical retrieval and presentation logic.
* **Plotly** provides flexible, high-quality analytical visualization.

The result is a modular workflow in which presentation logic remains separate from the underlying data engineering architecture.

---

## Dimensional Modeling and SCD Strategy

The Gold layer applies dimensional modeling techniques to create stable, business-oriented analytical structures from the transformed source data.

### SCD Type 1 Dimensions

Two dimension models use Slowly Changing Dimension Type 1 behavior. When a dimensional attribute changes, the current value replaces the prior value rather than creating a historical version.

SCD Type 1 is appropriate for these models because their purpose is to represent the current descriptive state of the corresponding business entities rather than preserve a history of every attribute change.

### SCD Type 2 Historical Sales Fact

The sales fact uses SCD Type 2 behavior to preserve historical versions of changing records.

Rather than overwriting an existing record when a tracked sales value changes, the model:

* Retains the prior version.
* Records when that version ceased to be current.
* Creates a new current version.
* Maintains effective and expiration timestamps that identify each version's period of validity.

The implementation was tested by intentionally changing a sales value and rerunning the transformation workflow. The resulting model retained both the original value and the updated value as separate historical versions, confirming that historical change tracking operated as designed.

### Date Modeling

An integer date key provides a consistent analytical relationship for date-based reporting and time-series analysis. This approach supports predictable joins while retaining a human-readable date for analysis and presentation.

Together, these models create a Gold layer designed not only for querying, but for maintaining consistent analytical relationships and appropriate historical context.

---

## Analytical Questions

The analytical layer was designed to answer business questions that extend beyond simple sales totals.

The analysis examines:

1. **Holiday Performance**
   How does average weekly sales performance differ between holiday and non-holiday periods, and how does the holiday effect vary across stores?

2. **Temperature and Sales**
   Is there a meaningful relationship between temperature and weekly sales, and does that relationship differ by store?

3. **Fuel Prices and Sales**
   How do monthly fuel-price movements relate to sales performance, both overall and at the individual-store level?

4. **CPI and Sales**
   How do year-over-year changes in store-associated CPI measures relate to store sales performance?

5. **Unemployment and Sales**
   How do year-over-year changes in store-associated unemployment measures relate to sales performance across stores?

6. **Store Size and Sales Productivity**
   How does store size relate to average weekly sales, and how does store performance change when sales are normalized by square footage?

7. **Department Performance**
   Which departments contribute the greatest share of sales, and how consistently do they perform across the reporting period?

These questions provide complementary perspectives on sales performance, external operating conditions, store productivity, and departmental contribution.

---

## Methodology and Engineering Decisions

Several methodological decisions were made to ensure that the analysis reflects the structure and limitations of the available data rather than introducing unsupported assumptions.

### Store-Associated Economic Measures

CPI and unemployment values differ substantially among stores during the same reporting periods. Averaging those values across the entire store portfolio could therefore create a composite measure that does not accurately represent the economic conditions associated with any individual store.

For this reason, CPI and unemployment relationships are evaluated within stores before results are compared across the portfolio. This preserves store-level variation and avoids potentially misleading conclusions created by indiscriminate averaging.

The source data does not provide geographic identifiers sufficient to establish the specific geographic area represented by each economic observation. These variables are therefore described as **store-associated CPI** and **store-associated unemployment measures** rather than being characterized as local, regional, or market-level economic indicators.

### Fuel Price Aggregation

Fuel-price analysis uses monthly average fuel prices rather than annual averages.

Monthly aggregation preserves meaningful variation over time while aligning fuel-price movements with monthly sales performance. Annual averaging would suppress much of that variation and provide too few meaningful observations for evaluating the relationship.

Store-level correlation analysis supplements the overall monthly view to determine whether the relationship between fuel prices and sales differs materially across stores.

### Store Size Normalization

Absolute sales alone do not provide a complete basis for comparing stores of substantially different sizes.

The analysis therefore supplements total and average weekly sales with **weekly sales per square foot**, providing a normalized measure of sales productivity. This allows high-volume stores to be distinguished from stores that generate stronger sales relative to their physical footprint.

The two perspectives are intentionally presented together because store scale and store productivity answer different business questions.

### Snowflake Aggregation and Python Presentation

Snowflake performs the filtering, grouping, statistical preparation, and aggregation required for each visualization before results are transferred to Python.

Python therefore receives only the data needed for the analytical figure being produced rather than retrieving detailed warehouse records and repeating transformation work locally.

This design:

* Reduces unnecessary data movement.
* Uses Snowflake for data-intensive processing.
* Keeps analytical calculations close to the governed data.
* Simplifies the Python presentation layer.
* Improves efficiency and execution speed.
* Maintains a clear separation between transformation and visualization responsibilities.

Plotly remains outside the Snowflake/dbt transformation architecture because visualization is a presentation concern rather than a warehouse-modeling responsibility. This separation also allows the analytical layer to support both interactive exploration and static figure export without coupling visualization logic to the underlying data models.

---

## Data Quality and Validation

Validation was treated as part of the engineering workflow rather than as a final inspection step.

### Source and Staging Validation

Raw-table and staging-model row counts were compared to confirm that source records were successfully ingested and represented in the transformation pipeline.

The validated source counts were:

| Dataset    |    Rows |
| ---------- | ------: |
| Stores     |      45 |
| Fact       |   8,190 |
| Department | 421,570 |

Staging models reproduced the corresponding source counts after standardization and preparation.

### dbt Testing

Automated dbt tests were used to validate model structure and relationships, including:

* Required-field `not_null` tests.
* Key uniqueness tests.
* Accepted structural expectations.
* Fact-to-dimension relationship tests.
* Model-level data quality rules.

The completed dbt transformation workflow executed successfully across all **9 of 9 models**, followed by **21 of 21 passing dbt tests**, with no warnings, errors, or skipped tests.

### SCD Type 2 Validation

Historical behavior was tested directly rather than inferred from successful model execution.

A controlled source-value change was introduced and the dbt workflow was rerun. The Gold-layer historical fact retained the prior value while creating a new current version with updated effective and expiration metadata.

This confirmed that the SCD Type 2 model preserved historical changes rather than overwriting them.

### Analytical Validation

Analytical queries were reviewed for appropriate aggregation grain, date treatment, and store-level context before visualization.

Particular attention was given to analyses involving CPI and unemployment because same-period observations differ by store. Maintaining within-store analytical grain prevents portfolio-level averaging from creating economically or statistically misleading composite measures.

Sales-per-square-foot calculations were similarly validated as a normalization measure rather than a replacement for absolute sales. Both measures are retained because they describe different dimensions of store performance.

Together, these validation practices provide traceability from raw source records through dimensional models and into the final analytical outputs.

---

## Key Business Findings

The analysis identified several meaningful patterns in Walmart sales performance while also showing that some intuitively plausible external factors have limited explanatory value.

### Holiday Sales Effect

Holiday periods produced one of the clearest sales patterns in the analysis. **40 of 45 stores (88.9%)** generated higher average weekly sales during holiday periods, with a **median holiday uplift of 7.66%**. The magnitude of the effect varied considerably by store, reinforcing the importance of evaluating store-level performance rather than relying only on portfolio averages.

### External Operating and Economic Factors

Temperature, fuel prices, and store-associated CPI showed relatively weak or inconsistent statistical relationships with sales. Fuel-price results in particular varied substantially across stores, providing little evidence of a uniform portfolio-wide effect.

Store-associated unemployment produced the most directionally consistent relationship among the external variables examined. The year-over-year unemployment percentage-point change had an overall relationship with sales of approximately **r = −0.142**, with **35 of 45 stores** showing a negative relationship. The effect remains modest and should not be interpreted as causal, but its consistency makes it noteworthy relative to the other external measures examined.

### Store Scale Versus Sales Productivity

Store size had a strong positive statistical relationship with average weekly sales (**r ≈ 0.846**), confirming that larger stores generally generate greater absolute sales volume.

The picture changes when performance is normalized by physical footprint. Store size showed a moderate negative relationship with weekly sales per square foot (**r ≈ −0.367**), demonstrating that greater scale does not necessarily imply greater space productivity.

This distinction illustrates why absolute sales and normalized performance measures should be evaluated together.

### Department Performance

Department-level analysis revealed meaningful differences in both sales contribution and performance consistency. Evaluating sales share together with variability provides a more useful operational perspective than ranking departments by revenue alone, helping distinguish major but volatile contributors from departments that provide more consistent revenue.

---

## Selected Analytical Visualizations

The Python/Plotly presentation layer produces interactive analytical charts as well as static figures for reporting and portfolio presentation. The following selected visualizations highlight several of the project's most important analytical findings and methodological decisions.

### Holiday Sales Uplift

<p align="center">
  <img src="images/Fig_1B_Holiday_Sales_Uplift_by_Store.png" alt="Holiday sales uplift by store" width="900">
</p>

<p align="center">
  <em>Figure 1B. Store-level holiday sales uplift, showing the broadly positive holiday effect while also revealing substantial differences in magnitude across stores.</em>
</p>

### Monthly Fuel Price and Sales Performance

<p align="center">
  <img src="images/Fig_3A_Monthly_Fuel_Price_and_Sales_Performance.png" alt="Monthly fuel price and sales performance" width="900">
</p>

<p align="center">
  <em>Figure 3A. Monthly fuel-price and sales performance. Monthly aggregation preserves temporal variation that would be obscured by annual averaging while illustrating the limited overall statistical relationship between the two measures.</em>
</p>

### Unemployment and Sales

<p align="center">
  <img src="images/Fig_5_Unemployment_YoY_Point_Change_Sales_Correlation_by_Store.png" alt="Unemployment year-over-year point change and sales relationship by store" width="900">
</p>

<p align="center">
  <em>Figure 5. Within-store relationship between year-over-year changes in store-associated unemployment and sales. The predominantly negative store-level results represent the most directionally consistent external relationship identified in the analysis.</em>
</p>

### Store Size and Sales Productivity

<p align="center">
  <img src="images/Fig6A_Size_v_avg_weekly_sales_Fig6B_weekly_sales_per_SF_by_store.png" alt="Store size, average weekly sales, and sales productivity" width="900">
</p>

<p align="center">
  <em>Figure 6A–6B. Combined analysis showing the strong positive relationship between store size and absolute weekly sales alongside the contrasting relationship revealed when sales performance is normalized by square footage.</em>
</p>

### Department Contribution and Consistency

<p align="center">
  <img src="images/Fig_7_Department_Sales_Contribution_and_Consistency.png" alt="Department sales contribution and consistency" width="900">
</p>

<p align="center">
  <em>Figure 7. Department sales contribution and consistency, combining revenue importance with performance variability to provide a broader view of departmental performance.</em>
</p>

### Full Analytical Report

The selected findings above represent only a portion of the completed analysis. Detailed methodology, statistical results, interpretation, limitations, and business implications are provided in the full **[Walmart Sales Performance Analytical Report](documentation/BI_Walmart%20Sales%20Performance%20-%20Analytical%20Report.pdf)**.

The complete set of analytical figures is also available in the repository's [`images/`](images/) directory.

---

## Running the Project

This project uses AWS S3 for source storage, Snowflake for cloud data warehousing and analytical processing, dbt for transformation and dimensional modeling, and Python/Plotly for analytical presentation.

### Prerequisites

To reproduce the complete pipeline, users will need:

* A Snowflake account with permission to create the required database objects.
* Access to an Amazon S3 bucket or another supported method for loading the source data into Snowflake.
* A dbt development environment configured to connect to Snowflake.
* Python 3 with the dependencies listed in `requirements.txt`.
* Git for cloning and managing the repository.

An AWS account is required only when reproducing the project's S3-based ingestion architecture. Users who load the supplied source files into Snowflake through another supported ingestion method can adapt the setup accordingly.

### 1. Clone the GitHub Repository

```bash
git clone <GITHUB-REPOSITORY-URL>
cd <REPOSITORY-DIRECTORY>
```

The final repository URL will be added after publication.

### 2. Create a Python Virtual Environment

Creating an isolated Python environment is recommended:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install Python Dependencies

```bash
pip install -r requirements.txt
```

The analytical presentation workflow requires the Snowflake Python connector, pandas, Plotly, and supporting visualization dependencies defined in `requirements.txt`.

### 4. Configure Snowflake and Source Ingestion

Use the SQL scripts in the repository's `sql/` directory to establish the required Snowflake environment and source-ingestion objects. The scripts are numbered in execution order from environment setup through source and model validation. The storage-integration script contains clearly identified environment-specific placeholders that must be replaced before execution.

Environment-specific values such as account information, AWS resources, storage-integration settings, roles, and credentials must be configured for the user's own environment.

The supplied CSV files are available in the repository's `data/` directory for reproducibility.

### 5. Configure and Run dbt

The repository's `dbt/` directory contains the transformation project used to build the Silver and Gold analytical layers.

Configure the dbt connection for your Snowflake environment, then execute the project models and tests.

Typical commands are:

```bash
dbt run
dbt test
```

The dbt workflow creates the staging, intermediate, dimensional, and historical models required by the analytical layer.

### 6. Run the Python Analysis

After the Snowflake and dbt layers have been created successfully, run:

```bash
python analysis/walmart_bi_analysis.py
```

The Python workflow queries aggregated analytical results from Snowflake and generates the Plotly visualizations used throughout the project.

Interactive charts are displayed during execution. Optional static figure export can also be enabled in the analytical workflow.

When enabled, newly generated figures are written to:

```text
outputs/figures/
```

The repository's `images/` directory contains the curated static figures used in the project documentation.

### 7. Review the Analytical Report

The completed analytical report is available in the repository at:

**[Walmart Sales Performance Analytical Report](documentation/BI_Walmart%20Sales%20Performance%20-%20Analytical%20Report.pdf)**

For users working from a local clone, the file is located at:

```text
documentation/BI_Walmart Sales Performance - Analytical Report.pdf
```

The report provides the full analytical methodology, findings, interpretation, limitations, and business implications underlying the selected results presented in this README.

---

## Skills Demonstrated

This project integrates data engineering, business intelligence, analytical methodology, and technical communication within a single end-to-end workflow.

### Data Engineering and Cloud Architecture

* AWS S3 cloud storage and source-data ingestion
* Snowflake external staging and cloud data warehousing
* Bronze–Silver–Gold layered data architecture
* SQL-based data preparation and validation
* Efficient warehouse-side analytical aggregation

### Transformation and Data Modeling

* dbt project development and model organization
* Staging, intermediate, and mart-layer transformations
* Dimensional modeling
* SCD Type 1 implementation
* SCD Type 2 historical change tracking
* Date-key design
* Referential-integrity and data-quality testing

### Analytics and Business Intelligence

* Store and department performance analysis
* Holiday-period analysis
* Time-series aggregation
* Store-level statistical analysis
* Economic and operating-factor analysis
* Sales-per-square-foot normalization
* Performance variability analysis
* Interpretation of statistical relationships without unsupported causal claims

### Python and Visualization

* Snowflake data retrieval from Python
* pandas analytical workflows
* Interactive Plotly visualization
* Static Plotly figure export
* Separation of warehouse processing from presentation logic

### Engineering Practices

* Reproducible project organization
* Automated data-quality testing
* Explicit validation of historical model behavior
* Separation of engineering and presentation responsibilities
* Documentation of assumptions and methodological limitations
* Git/GitHub version control
* Technical and analytical documentation

---

## Limitations and Future Enhancements

The project demonstrates a complete business intelligence workflow, but the available source data places several limits on the conclusions that can reasonably be drawn.

### Data Limitations

The source data does not provide geographic identifiers sufficient to determine the specific geographic area represented by the CPI, unemployment, temperature, or fuel-price observations associated with each store.

For this reason, economic variables are described as **store-associated measures**, and the analysis avoids assigning unsupported local or regional interpretations to them.

The dataset is also observational. Statistical relationships identified in the analysis should therefore not be interpreted as evidence of causation.

### Potential Future Enhancements

Future development could extend the project by:

* Adding geographic reference data to support validated regional or market-level analysis.
* Incorporating additional economic or demographic variables.
* Extending the historical period to evaluate whether identified relationships remain stable over longer time horizons.
* Adding forecasting models for store or department sales.
* Expanding automated dbt testing and source-freshness monitoring.
* Introducing orchestration for scheduled ingestion, transformation, testing, and analytical refresh.
* Adding a dedicated interactive BI application or dashboard for broader business-user access.

These enhancements would build on the existing architecture without changing the project's core separation of ingestion, transformation, modeling, analytical processing, and presentation.

---

## About the Author

**Peter Lachance**

Engineer, executive advisor, and data professional focused on applying disciplined analytical thinking to business and operational problems.

This project is part of a broader portfolio demonstrating data engineering, business intelligence, cloud architecture, analytics, and the practical application of engineering judgment.

**GitHub:** [peteralachance](https://github.com/peteralachance)

**LinkedIn:** https://www.linkedin.com/in/peteralachance/

**Email:** PeterALachance@gmail.com

---

## Acknowledgments

The source retail datasets were provided for educational analysis and portfolio development.

This repository represents an independently implemented business intelligence solution built from the supplied source data and project requirements. Architecture, transformation design, analytical methodology, validation, visual presentation, and technical documentation were developed as part of the completed project.

---

## License

This project is provided under the terms of the repository's license. See [`LICENSE`](LICENSE) for details.
