import json


class reader:
    filepath = ''

    def __init__(self, filepath):
        self.filepath = filepath

    def read_json(self):
        my_data = {}
        with open(self.filepath, 'r', encoding='utf-8') as f:
            my_data = json.load(f)
            return my_data

    def read_text(self):
        with open(self.filepath, 'r', encoding='utf-8') as f:
            return f.read()
