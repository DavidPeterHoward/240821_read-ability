import json
import os
from PyQt6.QtCore import QObject, pyqtSignal
from nltk.corpus import wordnet
from langchain_community.llms import Ollama
from langchain.prompts import PromptTemplate
from langchain_core.runnables import RunnablePassthrough
import nltk
from nltk.corpus import stopwords

class DefinitionWorker(QObject):
    finished = pyqtSignal(str, str)

    def __init__(self, langchain_handler, word):
        super().__init__()
        self.langchain_handler = langchain_handler
        self.word = word

    def run(self):
        definition = self.langchain_handler.get_definition(self.word)
        self.finished.emit(self.word, definition)

class LangchainHandler:
    def __init__(self):
        self.llm = Ollama(model="llama3.1:8b-instruct-q4_0")
        self.define_prompt = PromptTemplate(
            input_variables=["word"],
            template="Define the word '{word}'. Provide its definition, usage, synonyms, antonyms, and pronunciation guide (in the format 'word: pro-nun-ci-a-tion')."
        )
        self.define_chain = self.define_prompt | self.llm | RunnablePassthrough()

    def get_definition(self, word):
        return self.define_chain.invoke({"word": word})

class DefinitionsManager:
    def __init__(self, definitions_file='definitions.json'):
        self.definitions_file = definitions_file
        self.definitions = self.load_definitions()
        self.langchain_handler = LangchainHandler()
        nltk.download('stopwords')
        self.stopwords = set(stopwords.words('english'))

    def load_definitions(self):
        if os.path.exists(self.definitions_file):
            with open(self.definitions_file, 'r') as f:
                return json.load(f)
        return {}

    def save_definitions(self):
        with open(self.definitions_file, 'w') as f:
            json.dump(self.definitions, f, indent=4)

    def get_definition(self, word, book_path=None, page=None):
        word = word.lower().strip()
        if len(word) <= 1 or not word.isalpha():
            return None

        # First, check if we have a stored definition
        if word in self.definitions:
            return self.definitions[word][0]['definition']

        # If not, try to get a definition from WordNet
        synsets = wordnet.synsets(word)
        if synsets:
            definition = synsets[0].definition()
            self.add_definition(word, definition, book_path, page)
            return definition

        return None  # No definition found

    def add_definition(self, word, definition, book_path=None, page=None):
        if word not in self.definitions:
            self.definitions[word] = []
        
        self.definitions[word].append({
            "definition": definition,
            "book": book_path,
            "page": page
        })
        self.save_definitions()

    def get_langchain_definition(self, word):
        worker = DefinitionWorker(self.langchain_handler, word)
        return worker

    def on_langchain_definition_finished(self, word, definition):
        self.add_definition(word, definition)

    def get_all_definitions(self):
        return self.definitions

    def remove_definition(self, word):
        if word in self.definitions:
            del self.definitions[word]
            self.save_definitions()

    def clear_definitions(self):
        self.definitions = {}
        self.save_definitions()

    def get_words_with_definitions(self):
        return list(self.definitions.keys())

    def get_definitions_for_book(self, book_path):
        book_definitions = {}
        for word, definitions in self.definitions.items():
            for definition in definitions:
                if definition['book'] == book_path:
                    if word not in book_definitions:
                        book_definitions[word] = []
                    book_definitions[word].append(definition)
        return book_definitions