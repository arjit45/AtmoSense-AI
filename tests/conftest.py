import sys
import os

# Add the 'apps/backend' directory to sys.path so that 'app' can be imported in tests.
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'apps', 'backend')))
