"""
DBT YAML Parser Module
Parses dbt properties yaml files and extracts model information
Supports both dbt properties (schema.yml) and dbt semantic models (MetricFlow)
"""

import yaml
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from enum import Enum


class DimensionType(Enum):
    """dbt MetricFlow dimension types"""
    CATEGORICAL = "categorical"
    TIME = "time"


class EntityType(Enum):
    """dbt MetricFlow entity types"""
    PRIMARY = "primary"
    FOREIGN = "foreign"
    UNIQUE = "unique"
    NATURAL = "natural"


@dataclass
class SemanticEntity:
    """Represents an entity in a dbt semantic model"""
    name: str
    expr: str
    type: str
    description: str = ""
    
    def is_primary(self) -> bool:
        return self.type == EntityType.PRIMARY.value


@dataclass
class SemanticDimension:
    """Represents a dimension in a dbt semantic model"""
    name: str
    type: str
    expr: Optional[str] = None
    description: str = ""
    type_params: Dict[str, Any] = field(default_factory=dict)
    
    def is_time(self) -> bool:
        return self.type == DimensionType.TIME.value
    
    def is_categorical(self) -> bool:
        return self.type == DimensionType.CATEGORICAL.value
    
    def get_time_granularity(self) -> Optional[str]:
        """Get time granularity if this is a time dimension"""
        if self.is_time() and self.type_params:
            return self.type_params.get('time_granularity')
        return None


@dataclass
class SemanticMeasure:
    """Represents a measure in a dbt semantic model"""
    name: str
    agg: str  # aggregation type: sum, avg, count, etc.
    expr: Optional[str] = None
    description: str = ""
    
    def get_aggregation(self) -> str:
        return self.agg.upper()


@dataclass
class SemanticModel:
    """Represents a dbt semantic model (MetricFlow)"""
    name: str
    description: str = ""
    model: str = ""  # ref('model_name')
    entities: List[SemanticEntity] = field(default_factory=list)
    dimensions: List[SemanticDimension] = field(default_factory=list)
    measures: List[SemanticMeasure] = field(default_factory=list)
    
    def get_primary_entity(self) -> Optional[SemanticEntity]:
        """Get the primary entity"""
        for entity in self.entities:
            if entity.is_primary():
                return entity
        return None
    
    def get_time_dimensions(self) -> List[SemanticDimension]:
        """Get time dimensions"""
        return [dim for dim in self.dimensions if dim.is_time()]
    
    def get_categorical_dimensions(self) -> List[SemanticDimension]:
        """Get categorical dimensions"""
        return [dim for dim in self.dimensions if dim.is_categorical()]


@dataclass
class Column:
    """Represents a column in a dbt model"""
    name: str
    description: str = ""
    data_type: Optional[str] = None
    meta: Dict[str, Any] = field(default_factory=dict)
    
    @property
    def masking_strategy(self) -> Optional[str]:
        """Extract masking strategy from meta if available"""
        return self.meta.get('masking_strategy')
    
    @property
    def sensitivity(self) -> Optional[str]:
        """Extract sensitivity from meta if available"""
        return self.meta.get('sensitivity')
    
    def infer_sql_type(self) -> str:
        """Infer SQL data type from masking strategy"""
        if not self.masking_strategy:
            return 'TEXT'
        
        type_mapping = {
            'NUMBER': 'NUMBER',
            'FLOAT': 'FLOAT',
            'TEXT': 'VARCHAR',
            'BOOLEAN': 'BOOLEAN',
            'TIMESTAMP_TZ': 'TIMESTAMP_TZ',
            'DATE': 'DATE'
        }
        return type_mapping.get(self.masking_strategy, 'TEXT')
    
    def is_likely_fact(self) -> bool:
        """Determine if column is likely a fact (numeric measure)"""
        numeric_types = ['NUMBER', 'FLOAT']
        
        # Check by masking strategy
        if self.masking_strategy in numeric_types:
            # Exclude ID fields
            if any(id_term in self.name.lower() for id_term in ['_id', 'id_', 'sk']):
                return False
            return True
        
        return False
    
    def is_likely_measure(self) -> bool:
        """Alias for is_likely_fact() - used in Cortex Analyst context"""
        return self.is_likely_fact()
    
    def is_likely_dimension(self) -> bool:
        """Determine if column is likely a dimension (categorical/descriptive)"""
        # IDs, text, dates, booleans are typically dimensions
        # Exclude time dimensions
        if not self.is_likely_fact() and not self.is_time_dimension():
            return True
        return False
    
    def is_time_dimension(self) -> bool:
        """Determine if column is likely a time dimension"""
        time_keywords = [
            'date', 'time', 'timestamp', 'datetime',
            'created_at', 'updated_at', 'deleted_at',
            'started_at', 'ended_at', 'completed_at',
            'year', 'month', 'day', 'quarter',
            '_at', '_date', '_time', '_dt'
        ]
        
        # Check by masking strategy
        if self.masking_strategy in ['TIMESTAMP_TZ', 'DATE', 'TIMESTAMP', 'DATETIME']:
            return True
        
        # Check by column name
        name_lower = self.name.lower()
        return any(kw in name_lower for kw in time_keywords)
    
    def is_likely_primary_key(self) -> bool:
        """Determine if column is likely a primary key"""
        pk_indicators = ['_id', 'id', '_sk', 'sk']
        name_lower = self.name.lower()
        
        # Check if name ends with or contains primary key indicators
        for indicator in pk_indicators:
            if name_lower.endswith(indicator) or name_lower == indicator:
                return True
        
        return False


@dataclass
class Model:
    """Represents a dbt model"""
    name: str
    description: str = ""
    columns: List[Column] = field(default_factory=list)
    meta: Dict[str, Any] = field(default_factory=dict)
    
    def get_column(self, name: str) -> Optional[Column]:
        """Get a column by name"""
        for col in self.columns:
            if col.name.lower() == name.lower():
                return col
        return None
    
    def get_likely_primary_keys(self) -> List[Column]:
        """Get columns that are likely primary keys"""
        return [col for col in self.columns if col.is_likely_primary_key()]
    
    def get_facts(self) -> List[Column]:
        """Get columns that are likely facts"""
        return [col for col in self.columns if col.is_likely_fact()]
    
    def get_dimensions(self) -> List[Column]:
        """Get columns that are likely dimensions"""
        return [col for col in self.columns if col.is_likely_dimension()]
    
    def get_time_dimensions(self) -> List[Column]:
        """Get columns that are likely time dimensions"""
        return [col for col in self.columns if col.is_time_dimension()]
    
    def get_common_columns(self, other_model: 'Model') -> List[str]:
        """Find columns common between this model and another"""
        self_cols = {col.name.lower() for col in self.columns}
        other_cols = {col.name.lower() for col in other_model.columns}
        common = self_cols & other_cols
        return list(common)


class DBTYamlParser:
    """Parser for dbt properties yaml files and semantic models"""
    
    def __init__(self, yaml_path: str):
        self.yaml_path = yaml_path
        self.models: List[Model] = []
        self.semantic_models: List[SemanticModel] = []
        
    def parse(self) -> List[Model]:
        """Parse the yaml file and return list of models"""
        with open(self.yaml_path, 'r') as f:
            data = yaml.safe_load(f)
        
        # Parse regular models
        if 'models' in data:
            for model_data in data['models']:
                model = self._parse_model(model_data)
                self.models.append(model)
        
        # Parse semantic models (MetricFlow)
        if 'semantic_models' in data:
            for sm_data in data['semantic_models']:
                semantic_model = self._parse_semantic_model(sm_data)
                self.semantic_models.append(semantic_model)
        
        if not self.models and not self.semantic_models:
            raise ValueError("No 'models' or 'semantic_models' found in yaml file")
        
        return self.models
    
    def has_semantic_models(self) -> bool:
        """Check if semantic models were found"""
        return len(self.semantic_models) > 0
    
    def _parse_model(self, model_data: Dict) -> Model:
        """Parse a single model from yaml data"""
        model = Model(
            name=model_data.get('name', ''),
            description=model_data.get('description', ''),
            meta=model_data.get('meta', {})
        )
        
        # Parse columns
        columns_data = model_data.get('columns', [])
        for col_data in columns_data:
            column = Column(
                name=col_data.get('name', ''),
                description=col_data.get('description', ''),
                meta=col_data.get('meta', {})
            )
            model.columns.append(column)
        
        return model
    
    def infer_relationships(self) -> List[Dict[str, Any]]:
        """
        Infer potential relationships between models based on common column names
        Returns list of potential relationship dictionaries
        """
        relationships = []
        
        for i, model1 in enumerate(self.models):
            for j, model2 in enumerate(self.models):
                if i >= j:  # Skip same model and avoid duplicates
                    continue
                
                common_cols = model1.get_common_columns(model2)
                
                # Check if any common column could be a foreign key
                for col_name in common_cols:
                    col1 = model1.get_column(col_name)
                    col2 = model2.get_column(col_name)
                    
                    if col1 and col2:
                        # Check if it's a potential key field
                        if col1.is_likely_primary_key() or col2.is_likely_primary_key():
                            relationships.append({
                                'from_model': model1.name,
                                'from_column': col_name,
                                'to_model': model2.name,
                                'to_column': col_name,
                                'confidence': 'high' if col1.is_likely_primary_key() and col2.is_likely_primary_key() else 'medium'
                            })
        
        return relationships
    
    def get_model_by_name(self, name: str) -> Optional[Model]:
        """Get a model by name"""
        for model in self.models:
            if model.name.lower() == name.lower():
                return model
        return None
    
    def get_semantic_model_by_name(self, name: str) -> Optional[SemanticModel]:
        """Get a semantic model by name"""
        for sm in self.semantic_models:
            if sm.name.lower() == name.lower():
                return sm
        return None
    
    def _parse_semantic_model(self, sm_data: Dict) -> SemanticModel:
        """Parse a single semantic model (MetricFlow format)"""
        semantic_model = SemanticModel(
            name=sm_data.get('name', ''),
            description=sm_data.get('description', ''),
            model=sm_data.get('model', '')
        )
        
        # Parse entities
        entities_data = sm_data.get('entities', [])
        for entity_data in entities_data:
            entity = SemanticEntity(
                name=entity_data.get('name', ''),
                expr=entity_data.get('expr', entity_data.get('name', '')),
                type=entity_data.get('type', 'natural'),
                description=entity_data.get('description', '')
            )
            semantic_model.entities.append(entity)
        
        # Parse dimensions
        dimensions_data = sm_data.get('dimensions', [])
        for dim_data in dimensions_data:
            dimension = SemanticDimension(
                name=dim_data.get('name', ''),
                type=dim_data.get('type', 'categorical'),
                expr=dim_data.get('expr', dim_data.get('name', '')),
                description=dim_data.get('description', ''),
                type_params=dim_data.get('type_params', {})
            )
            semantic_model.dimensions.append(dimension)
        
        # Parse measures
        measures_data = sm_data.get('measures', [])
        for measure_data in measures_data:
            measure = SemanticMeasure(
                name=measure_data.get('name', ''),
                agg=measure_data.get('agg', 'sum'),
                expr=measure_data.get('expr', measure_data.get('name', '')),
                description=measure_data.get('description', '')
            )
            semantic_model.measures.append(measure)
        
        return semantic_model


def parse_dbt_yaml(yaml_path: str) -> List[Model]:
    """
    Convenience function to parse a dbt yaml file
    
    Args:
        yaml_path: Path to the dbt properties yaml file
        
    Returns:
        List of Model objects
    """
    parser = DBTYamlParser(yaml_path)
    return parser.parse()

