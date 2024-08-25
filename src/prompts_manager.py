import json
import os
from PyQt6.QtCore import QObject, pyqtSignal
from langchain_community.llms import Ollama
from langchain.prompts import PromptTemplate
from langchain_core.runnables import RunnablePassthrough

class PromptWorker(QObject):
    finished = pyqtSignal(str, str)

    def __init__(self, langchain_handler, prompt, context):
        super().__init__()
        self.langchain_handler = langchain_handler
        self.prompt = prompt
        self.context = context

    def run(self):
        result = self.langchain_handler.run_prompt(self.prompt, self.context)
        self.finished.emit(self.prompt['title'], result)

class LangchainHandler:
    def __init__(self):
        self.llm = Ollama(model="llama3.1:8b-instruct-q4_0")

    def run_prompt(self, prompt, context):
        prompt_template = PromptTemplate(
            input_variables=["context"],
            template=prompt['content']
        )
        chain = prompt_template | self.llm | RunnablePassthrough()
        return chain.invoke({"context": context})

class PromptsManager:
    def __init__(self, prompts_file='prompts.json'):
        self.prompts_file = prompts_file
        self.prompts = self.load_prompts()
        self.langchain_handler = LangchainHandler()

    def load_prompts(self):
        if os.path.exists(self.prompts_file):
            with open(self.prompts_file, 'r') as f:
                return json.load(f)
        return []

    def save_prompts(self):
        with open(self.prompts_file, 'w') as f:
            json.dump(self.prompts, f, indent=4)

    def get_all_prompts(self):
        return self.prompts

    def add_prompt(self, title, content):
        new_prompt = {
            "title": title,
            "content": content
        }
        self.prompts.append(new_prompt)
        self.save_prompts()

    def edit_prompt(self, index, title, content):
        if 0 <= index < len(self.prompts):
            self.prompts[index] = {
                "title": title,
                "content": content
            }
            self.save_prompts()

    def delete_prompt(self, index):
        if 0 <= index < len(self.prompts):
            del self.prompts[index]
            self.save_prompts()

    def get_prompt(self, index):
        if 0 <= index < len(self.prompts):
            return self.prompts[index]
        return None

    def run_prompt(self, prompt_index, context):
        if 0 <= prompt_index < len(self.prompts):
            prompt = self.prompts[prompt_index]
            worker = PromptWorker(self.langchain_handler, prompt, context)
            return worker
        return None

    def on_prompt_finished(self, title, result):
        # This method can be used to handle the result of an asynchronous prompt execution
        # For now, we'll just print the result, but you can extend this as needed
        print(f"Prompt '{title}' finished. Result: {result}")

    def clear_prompts(self):
        self.prompts = []
        self.save_prompts()

    def get_prompt_titles(self):
        return [prompt['title'] for prompt in self.prompts]

    def import_prompts(self, file_path):
        try:
            with open(file_path, 'r') as f:
                imported_prompts = json.load(f)
            if isinstance(imported_prompts, list):
                self.prompts.extend(imported_prompts)
                self.save_prompts()
                return True
            return False
        except Exception as e:
            print(f"Error importing prompts: {str(e)}")
            return False

    def export_prompts(self, file_path):
        try:
            with open(file_path, 'w') as f:
                json.dump(self.prompts, f, indent=4)
            return True
        except Exception as e:
            print(f"Error exporting prompts: {str(e)}")
            return False