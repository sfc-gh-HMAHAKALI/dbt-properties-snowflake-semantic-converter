"""
Cortex Analyst YAML Generator
Generates Cortex Analyst semantic YAML files from dbt models
"""

from typing import List, Dict, Optional, Any
from dataclasses import dataclass, field
import yaml


@dataclass
class CortexTable:
    """Represents a table in Cortex Analyst format"""
    name: str
    description: str
    base_table: Dict[str, str]  # database, schema, table
    dimensions: List[Dict[str, Any]] = field(default_factory=list)
    time_dimensions: List[Dict[str, Any]] = field(default_factory=list)
    measures: List[Dict[str, Any]] = field(default_factory=list)


class CortexAnalystGenerator:
    """Generates Cortex Analyst YAML from dbt models"""
    
    def __init__(self, model_name: str, description: str = ""):
        self.model_name = model_name
        self.description = description
        self.tables: List[CortexTable] = []
    
    def add_table(self, name: str, description: str, 
                  database: str, schema: str, table: str):
        """Add a table to the Cortex Analyst model"""
        cortex_table = CortexTable(
            name=name,
            description=description,
            base_table={
                'database': database,
                'schema': schema,
                'table': table
            }
        )
        self.tables.append(cortex_table)
    
    def add_dimension(self, table_name: str, name: str, expr: str,
                      data_type: str, description: str = "",
                      synonyms: List[str] = None, 
                      sample_values: List[str] = None,
                      unique: bool = False):
        """Add a dimension to a table"""
        table = self._get_table(table_name)
        if not table:
            return
        
        dimension = {
            'name': name,
            'expr': expr,
            'data_type': data_type
        }
        
        if description:
            dimension['description'] = description
        if synonyms:
            dimension['synonyms'] = synonyms
        if sample_values:
            dimension['sample_values'] = sample_values
        if unique:
            dimension['unique'] = unique
        
        table.dimensions.append(dimension)
    
    def add_time_dimension(self, table_name: str, name: str, expr: str,
                           data_type: str, description: str = "",
                           synonyms: List[str] = None, unique: bool = False):
        """Add a time dimension to a table"""
        table = self._get_table(table_name)
        if not table:
            return
        
        time_dimension = {
            'name': name,
            'expr': expr,
            'data_type': data_type
        }
        
        if description:
            time_dimension['description'] = description
        if synonyms:
            time_dimension['synonyms'] = synonyms
        if unique:
            time_dimension['unique'] = unique
        
        table.time_dimensions.append(time_dimension)
    
    def add_measure(self, table_name: str, name: str, expr: str,
                    data_type: str, default_aggregation: str,
                    description: str = "", synonyms: List[str] = None):
        """Add a measure to a table"""
        table = self._get_table(table_name)
        if not table:
            return
        
        measure = {
            'name': name,
            'expr': expr,
            'data_type': data_type,
            'default_aggregation': default_aggregation.lower()
        }
        
        if description:
            measure['description'] = description
        if synonyms:
            measure['synonyms'] = synonyms
        
        table.measures.append(measure)
    
    def _get_table(self, table_name: str) -> Optional[CortexTable]:
        """Get a table by name"""
        for table in self.tables:
            if table.name == table_name:
                return table
        return None
    
    def generate_yaml(self) -> str:
        """Generate the Cortex Analyst YAML"""
        output = {
            'name': self.model_name,
            'tables': []
        }
        
        if self.description:
            output['description'] = self.description
        
        for table in self.tables:
            table_dict = {
                'name': table.name,
                'base_table': table.base_table
            }
            
            if table.description:
                table_dict['description'] = table.description
            
            if table.dimensions:
                table_dict['dimensions'] = table.dimensions
            
            if table.time_dimensions:
                table_dict['time_dimensions'] = table.time_dimensions
            
            if table.measures:
                table_dict['measures'] = table.measures
            
            output['tables'].append(table_dict)
        
        return yaml.dump(output, default_flow_style=False, sort_keys=False)
    
    def to_dict(self) -> Dict[str, Any]:
        """Export as dictionary"""
        output = {
            'name': self.model_name,
            'tables': []
        }
        
        if self.description:
            output['description'] = self.description
        
        for table in self.tables:
            table_dict = {
                'name': table.name,
                'description': table.description,
                'base_table': table.base_table,
                'dimensions': table.dimensions,
                'time_dimensions': table.time_dimensions,
                'measures': table.measures
            }
            output['tables'].append(table_dict)
        
        return output

