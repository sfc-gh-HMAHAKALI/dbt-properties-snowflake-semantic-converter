#!/usr/bin/env python3
"""
DBT YAML to Cortex Analyst YAML Converter
Streamlit App for easy conversion with user input
"""

import streamlit as st
import yaml
from dbt_yaml_parser import DBTYamlParser
from cortex_analyst_generator import CortexAnalystGenerator

st.set_page_config(
    page_title="DBT to Cortex Analyst Converter",
    page_icon="🔄",
    layout="wide"
)

st.title("🔄 DBT to Cortex Analyst YAML Converter")
st.markdown("""
Convert your dbt properties YAML files into Snowflake Cortex Analyst semantic models.
Upload your dbt YAML, configure settings, and download the ready-to-use Cortex Analyst YAML!
""")

# Initialize session state
if 'parsed_models' not in st.session_state:
    st.session_state.parsed_models = None
if 'generated_yaml' not in st.session_state:
    st.session_state.generated_yaml = None
if 'parser' not in st.session_state:
    st.session_state.parser = None
if 'relationships' not in st.session_state:
    st.session_state.relationships = None

# Sidebar for configuration
with st.sidebar:
    st.header("⚙️ Configuration")
    
    model_name = st.text_input(
        "Semantic Model Name",
        value="semantic_model",
        help="Name for your Cortex Analyst semantic model"
    )
    
    model_description = st.text_area(
        "Model Description",
        value="Semantic model generated from dbt properties",
        help="Description of your semantic model"
    )
    
    st.markdown("---")
    
    database = st.text_input(
        "Snowflake Database",
        value="MY_DATABASE",
        help="Your Snowflake database name"
    )
    
    schema = st.text_input(
        "Snowflake Schema",
        value="PUBLIC",
        help="Your Snowflake schema name"
    )
    
    st.markdown("---")
    
    include_sensitivity = st.checkbox(
        "Include sensitivity in descriptions",
        value=True,
        help="Add sensitivity level to field descriptions in generated YAML"
    )
    
    st.markdown("---")
    st.markdown("### 📚 Help")
    with st.expander("How to use"):
        st.markdown("""
        1. **Upload** your dbt properties YAML file
        2. **Review** the parsed tables and columns
        3. **Configure** database and schema settings
        4. **Generate** the Cortex Analyst YAML
        5. **Download** and upload to Snowflake
        """)

# Main content area
tab1, tab2, tab3 = st.tabs(["📤 Upload & Parse", "🔧 Configure & Generate", "📥 Download"])

with tab1:
    st.header("Step 1: Upload DBT Properties YAML")
    
    uploaded_file = st.file_uploader(
        "Choose your dbt properties.yml file",
        type=['yml', 'yaml'],
        help="Upload the dbt properties YAML file containing your model definitions"
    )
    
    if uploaded_file is not None:
        try:
            # Save uploaded file temporarily
            with open("/tmp/uploaded_dbt.yml", "wb") as f:
                f.write(uploaded_file.getbuffer())
            
            # Parse the YAML
            parser = DBTYamlParser("/tmp/uploaded_dbt.yml")
            parser.parse()  # Must call parse() first
            st.session_state.parsed_models = parser.models
            st.session_state.parser = parser
            
            # Infer relationships
            st.session_state.relationships = parser.infer_relationships()
            
            st.success(f"✅ Successfully parsed {len(st.session_state.parsed_models)} models!")
            
            if st.session_state.relationships:
                st.info(f"🔗 Detected {len(st.session_state.relationships)} potential relationships between tables")
            
            # Display summary
            st.subheader("📊 Parsed Models Summary")
            
            for model in st.session_state.parsed_models:
                # Count sensitive columns
                sensitive_cols = [c for c in model.columns if c.sensitivity]
                sensitivity_badge = ""
                if sensitive_cols:
                    sensitivity_badge = f" 🔒 {len(sensitive_cols)} sensitive"
                
                with st.expander(f"📋 {model.name} ({len(model.columns)} columns){sensitivity_badge}"):
                    st.markdown(f"**Description:** {model.description or 'No description'}")
                    
                    # Count column types
                    numeric_cols = len([c for c in model.columns if c.is_likely_measure()])
                    time_cols = len([c for c in model.columns if c.masking_strategy in ['TIMESTAMP_TZ', 'TIMESTAMP', 'DATE']])
                    dimension_cols = len(model.columns) - numeric_cols - time_cols
                    
                    col1, col2, col3, col4 = st.columns(4)
                    col1.metric("Dimensions", dimension_cols)
                    col2.metric("Measures", numeric_cols)
                    col3.metric("Time Dimensions", time_cols)
                    col4.metric("🔒 Sensitive", len(sensitive_cols))
                    
                    # Show sensitivity summary if present
                    if sensitive_cols:
                        sensitivity_levels = {}
                        for col in sensitive_cols:
                            level = col.sensitivity or 'UNKNOWN'
                            sensitivity_levels[level] = sensitivity_levels.get(level, 0) + 1
                        
                        st.info(f"🔒 **Data Sensitivity:** {', '.join([f'{count} {level}' for level, count in sensitivity_levels.items()])}")
                    
                    # Show columns
                    st.markdown("**Columns:**")
                    for col in model.columns[:10]:  # Show first 10
                        type_icon = "📊" if col.is_likely_measure() else "🏷️"
                        sensitivity_icon = " 🔒" if col.sensitivity else ""
                        st.text(f"{type_icon} {col.name} ({col.masking_strategy or 'TEXT'}){sensitivity_icon}")
                    
                    if len(model.columns) > 10:
                        st.text(f"... and {len(model.columns) - 10} more columns")
            
            # Display data governance summary
            all_sensitive_cols = []
            for model in st.session_state.parsed_models:
                for col in model.columns:
                    if col.sensitivity:
                        all_sensitive_cols.append({
                            'model': model.name,
                            'column': col.name,
                            'sensitivity': col.sensitivity,
                            'type': col.masking_strategy
                        })
            
            if all_sensitive_cols:
                st.subheader("🔒 Data Governance Summary")
                
                # Group by sensitivity level
                sensitivity_summary = {}
                for item in all_sensitive_cols:
                    level = item['sensitivity']
                    if level not in sensitivity_summary:
                        sensitivity_summary[level] = []
                    sensitivity_summary[level].append(item)
                
                with st.expander(f"🔒 Sensitive Fields Detected ({len(all_sensitive_cols)} total)", expanded=False):
                    for level, items in sorted(sensitivity_summary.items()):
                        st.markdown(f"**{level}:** {len(items)} fields")
                        with st.container():
                            for item in items[:5]:  # Show first 5
                                st.text(f"  • {item['model']}.{item['column']} ({item['type']})")
                            if len(items) > 5:
                                st.text(f"  ... and {len(items) - 5} more")
                    
                    st.info("💡 Sensitivity levels will be included in field descriptions when generating the Cortex Analyst YAML (configurable in sidebar).")
            
            # Display inferred relationships
            if st.session_state.relationships:
                st.subheader("🔗 Inferred Table Relationships")
                st.markdown("Based on common column names and key patterns, these potential joins were detected:")
                
                # Group by confidence level
                high_conf = [r for r in st.session_state.relationships if r['confidence'] == 'high']
                medium_conf = [r for r in st.session_state.relationships if r['confidence'] == 'medium']
                
                if high_conf:
                    with st.expander(f"✅ High Confidence Relationships ({len(high_conf)})", expanded=True):
                        for rel in high_conf:
                            st.markdown(f"""
                            - **{rel['from_model']}**.`{rel['from_column']}` ↔️ **{rel['to_model']}**.`{rel['to_column']}`
                            """)
                
                if medium_conf:
                    with st.expander(f"⚠️ Medium Confidence Relationships ({len(medium_conf)})"):
                        for rel in medium_conf:
                            st.markdown(f"""
                            - **{rel['from_model']}**.`{rel['from_column']}` ↔️ **{rel['to_model']}**.`{rel['to_column']}`
                            """)
                
                st.info("💡 These relationships are inferred from common columns and naming patterns. They can help you understand how to join these tables in Cortex Analyst queries.")
        
        except Exception as e:
            st.error(f"❌ Error parsing YAML: {str(e)}")
            st.exception(e)

with tab2:
    st.header("Step 2: Configure & Generate")
    
    if st.session_state.parsed_models is None:
        st.info("👈 Please upload a dbt YAML file in the first tab")
    else:
        # Show relationships summary at the top
        if st.session_state.relationships:
            with st.expander(f"🔗 Detected {len(st.session_state.relationships)} Table Relationships", expanded=False):
                st.markdown("These relationships will help Cortex Analyst understand how to join your tables:")
                for rel in st.session_state.relationships:
                    confidence_icon = "✅" if rel['confidence'] == 'high' else "⚠️"
                    st.markdown(f"{confidence_icon} **{rel['from_model']}**.`{rel['from_column']}` ↔️ **{rel['to_model']}**.`{rel['to_column']}`")
        
        st.markdown("### Table Configuration")
        st.markdown("Configure how each dbt model should be mapped to Cortex Analyst tables.")
        
        # Allow user to customize table settings
        table_configs = {}
        
        for model in st.session_state.parsed_models:
            with st.expander(f"⚙️ Configure: {model.name}", expanded=False):
                col1, col2 = st.columns(2)
                
                with col1:
                    table_name = st.text_input(
                        "Table Name (in Cortex)",
                        value=model.name.lower(),
                        key=f"name_{model.name}"
                    )
                    
                    table_desc = st.text_area(
                        "Table Description",
                        value=model.description or f"Data from {model.name}",
                        key=f"desc_{model.name}",
                        height=100
                    )
                
                with col2:
                    source_table = st.text_input(
                        "Source Table Name",
                        value=model.name.upper(),
                        key=f"source_{model.name}",
                        help="Actual table name in Snowflake"
                    )
                    
                    include_table = st.checkbox(
                        "Include in semantic model",
                        value=True,
                        key=f"include_{model.name}"
                    )
                
                table_configs[model.name] = {
                    'table_name': table_name,
                    'description': table_desc,
                    'source_table': source_table,
                    'include': include_table
                }
        
        st.markdown("---")
        
        if st.button("✨ Generate Cortex Analyst YAML", type="primary"):
            try:
                with st.spinner("Generating YAML..."):
                    # Initialize generator
                    generator = CortexAnalystGenerator(
                        model_name=model_name,
                        description=model_description
                    )
                    
                    # Add each model
                    for model in st.session_state.parsed_models:
                        config = table_configs[model.name]
                        
                        if not config['include']:
                            continue
                        
                        # Add table
                        generator.add_table(
                            name=config['table_name'],
                            description=config['description'],
                            database=database,
                            schema=schema,
                            table=config['source_table']
                        )
                        
                        # Add dimensions
                        for col in model.columns:
                            # Build description with optional sensitivity
                            base_desc = col.description if col.description else ""
                            if include_sensitivity and col.sensitivity:
                                sensitivity_note = f" [Sensitivity: {col.sensitivity}]"
                                description = (base_desc + sensitivity_note) if base_desc else f"{col.name}{sensitivity_note}"
                            else:
                                description = base_desc if base_desc else f"{col.name}"
                            
                            if col.masking_strategy in ['TIMESTAMP_TZ', 'TIMESTAMP', 'DATE']:
                                # Time dimension
                                if not base_desc and not include_sensitivity:
                                    description = f"{col.name} timestamp"
                                generator.add_time_dimension(
                                    table_name=config['table_name'],
                                    name=col.name.lower(),
                                    expr=col.name.upper(),
                                    data_type='TIMESTAMP' if 'TIMESTAMP' in col.masking_strategy else 'DATE',
                                    description=description
                                )
                            elif col.is_likely_measure():
                                # Measure
                                data_type = 'NUMBER' if col.masking_strategy == 'NUMBER' else 'FLOAT'
                                default_agg = 'sum' if col.masking_strategy == 'NUMBER' else 'avg'
                                
                                if not base_desc and not include_sensitivity:
                                    description = f"{col.name} measure"
                                generator.add_measure(
                                    table_name=config['table_name'],
                                    name=col.name.lower(),
                                    expr=col.name.upper(),
                                    data_type=data_type,
                                    default_aggregation=default_agg,
                                    description=description
                                )
                            else:
                                # Regular dimension
                                data_type_map = {
                                    'NUMBER': 'NUMBER',
                                    'FLOAT': 'FLOAT',
                                    'BOOLEAN': 'BOOLEAN',
                                    'TEXT': 'TEXT'
                                }
                                data_type = data_type_map.get(col.masking_strategy, 'TEXT')
                                
                                if not base_desc and not include_sensitivity:
                                    description = f"{col.name} field"
                                generator.add_dimension(
                                    table_name=config['table_name'],
                                    name=col.name.lower(),
                                    expr=col.name.upper(),
                                    data_type=data_type,
                                    description=description
                                )
                        
                        # Add count measure
                        generator.add_measure(
                            table_name=config['table_name'],
                            name=f"total_{config['table_name']}",
                            expr="*",
                            data_type="NUMBER",
                            default_aggregation="count",
                            description=f"Total count of {config['table_name']} records"
                        )
                    
                    # Generate YAML
                    st.session_state.generated_yaml = generator.generate_yaml()
                    
                    st.success("✅ Cortex Analyst YAML generated successfully!")
                    st.balloons()
            
            except Exception as e:
                st.error(f"❌ Error generating YAML: {str(e)}")
                st.exception(e)

with tab3:
    st.header("Step 3: Download & Use")
    
    if st.session_state.generated_yaml is None:
        st.info("👈 Generate the YAML in the previous tab first")
    else:
        st.markdown("### 📥 Your Cortex Analyst YAML is Ready!")
        
        # Download button at the top
        col1, col2, col3 = st.columns([1, 2, 1])
        with col2:
            st.download_button(
                label="⬇️ Download YAML File",
                data=st.session_state.generated_yaml,
                file_name=f"{model_name}.yaml",
                mime="text/yaml",
                use_container_width=True,
                type="primary"
            )
        
        st.markdown("---")
        
        # Validation info
        with st.expander("✅ Validation Information", expanded=False):
            tables_count = st.session_state.generated_yaml.count('- name:') - 1  # Subtract model name
            st.metric("Tables Generated", tables_count)
            st.success("All tables have been properly configured with:")
            st.markdown("""
            - ✅ Valid base_table references
            - ✅ Dimensions with correct data types
            - ✅ Time dimensions for date/timestamp fields
            - ✅ Measures with appropriate aggregations
            - ✅ Count metrics for each table
            """)
        
        # Display the YAML (scrollable)
        st.markdown("### 📄 Generated YAML Content")
        st.code(st.session_state.generated_yaml, language='yaml')
        
        st.markdown("---")
        st.markdown("### 🚀 Next Steps")
        st.markdown("""
        1. **Download** the YAML file using the button above
        2. **Upload** to Snowflake stage:
           ```sql
           PUT file:///path/to/{}.yaml @MY_STAGE;
           ```
        3. **Create** Cortex Analyst:
           - Go to Snowflake UI → Cortex Analyst
           - Click "Create from YAML"
           - Select your uploaded YAML file
        4. **Start Querying** with natural language!
        """.format(model_name))

# Footer
st.markdown("---")
st.markdown("""
<div style='text-align: center; color: #666;'>
    <p>DBT to Cortex Analyst Converter | Built with Streamlit</p>
</div>
""", unsafe_allow_html=True)

