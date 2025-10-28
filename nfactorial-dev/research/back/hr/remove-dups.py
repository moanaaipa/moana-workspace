def remove_duplicates_from_file(file_path):
    try:
        # Read all lines from the file
        with open(file_path, 'r') as file:
            lines = file.readlines()
        
        # Remove duplicates while preserving order
        unique_lines = list(dict.fromkeys(line.strip() for line in lines))
        
        # Write back the unique lines to the file
        with open(file_path, 'w') as file:
            file.write('\n'.join(unique_lines) + '\n')
        
        print(f"Duplicates removed and {file_path} updated successfully.")
    except FileNotFoundError:
        print(f"Error: File {file_path} not found.")
    except Exception as e:
        print(f"An error occurred: {e}")

# Specify the file path
file_path = "all.txt"

# Call the function to remove duplicates
remove_duplicates_from_file(file_path)
