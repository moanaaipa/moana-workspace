import json


file_path = '/home/effuone/Documents/Job/nfactorial/research/back/data/acq.json'

with open(file_path, 'r') as file:
    data = json.load(file)
    with open('/home/effuone/Documents/Job/nfactorial/research/back/data/urls.txt', 'w') as output_file:
        for episode in data:
            output_file.write(episode['url'] + '\n')