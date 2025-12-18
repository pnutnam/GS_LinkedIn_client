import argparse
import logging
from modules.matcher import process_target

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def main():
    parser = argparse.ArgumentParser(description="LinkedIn Scraper & Matcher")
    parser.add_argument("input_file", help="Path to text file containing list of URLs")
    args = parser.parse_args()
    
    try:
        with open(args.input_file, "r") as f:
            lines = [l.strip() for l in f.readlines() if l.strip()]
            
        print(f"Loaded {len(lines)} targets.")
        
        for url in lines:
            process_target(url)
            
    except FileNotFoundError:
        print(f"Error: File {args.input_file} not found.")

if __name__ == "__main__":
    main()
