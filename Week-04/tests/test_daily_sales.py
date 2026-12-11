import subprocess
import sys
import pytest
from daily_sales import calculate_daily_sales
from pathlib import Path



def test_calculate_daily_sales(tmp_path):