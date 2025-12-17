import pytest
import pandas as pd
from app.core.data_ops import DataOpsLayer

def test_data_ops_initialization():
    """Test DataOpsLayer initialization"""
    data_ops = DataOpsLayer()
    assert data_ops is not None
    assert hasattr(data_ops, 'supported_markets')

def test_generate_sample_data():
    """Test sample data generation"""
    data_ops = DataOpsLayer()
    df = data_ops._generate_realistic_sample_data('AAPL', 'US', '1mo')
    
    assert isinstance(df, pd.DataFrame)
    assert len(df) > 0
    assert 'Open' in df.columns
    assert 'High' in df.columns
    assert 'Low' in df.columns
    assert 'Close' in df.columns
    assert 'Volume' in df.columns

def test_data_validation():
    """Test data validation"""
    data_ops = DataOpsLayer()
    df = data_ops._generate_realistic_sample_data('AAPL', 'US', '1mo')
    validated_df = data_ops._validate_and_clean_data(df)
    
    assert validated_df is not None
    assert len(validated_df) > 0