import json

# List of input files
input_files = ['frontend.jsonl', 'backend.jsonl', 'ios.jsonl', 'android.jsonl', 'software-developer.jsonl', 
               'software-engineer.jsonl', 'fullstack.jsonl', 'mobile.jsonl', 
               'data-scientist.jsonl', 'data-engineer.jsonl', 'data-analyst.jsonl'
               ]

output_file = 'all.txt'

# Set to store unique URLs
unique_urls = set()

# Process each file
for input_file in input_files:
    try:
        with open(input_file, 'r', encoding='utf-8') as file:
            total_cnt = 0
            valid_cnt = 0
            for line in file:
                total_cnt += 1
                try:
                    # Parse JSON line
                    data = json.loads(line)
                    # Extract the URL if it exists
                    url = data.get('linkedInMemberProfileUrnResolutionResult', {}).get('publicProfileUrl')
                    if url:
                        unique_urls.add(url)
                        valid_cnt += 1
                except json.JSONDecodeError as e:
                    print(f"Skipping invalid JSON in {input_file}: {e}")
            print(f"{input_file}: {total_cnt} -> {valid_cnt}")
    except FileNotFoundError:
        print(f"File not found: {input_file}")

# Write unique URLs to the output file
with open(output_file, 'a', encoding='utf-8') as file:
    for url in unique_urls:
        # Save each URL as a JSON line
        file.write(url + '\n')

print(f"Processed {len(unique_urls)} unique URLs. Output saved to {output_file}.")
