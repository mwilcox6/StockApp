"""
Dollas & Divas Stock Analysis App
Main entry point for the Streamlit multipage application
"""

import streamlit as st
import sys
import os

# Add current directory to path for imports
current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, current_dir)

def main():
    """Main application entry point"""
    
    # Import the home page module
    try:
        from pages import home_page
        # Run the home page
        home_page.main()
    except ImportError:
        # Fallback to direct import if pages module doesn't work
        try:
            import importlib.util
            spec = importlib.util.spec_from_file_location(
                "home_page", 
                os.path.join(current_dir, "0_Home.py")
            )
            home_page = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(home_page)
            home_page.main()
        except Exception as e:
            st.error(f"Failed to load home page: {e}")
            st.info("Please ensure all dependencies are installed and the app structure is correct.")

if __name__ == "__main__":
    main()
