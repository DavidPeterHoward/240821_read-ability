import json
import os
from PyQt6.QtGui import QFont, QColor

class SettingsManager:
    def __init__(self, settings_file='settings.json'):
        self.settings_file = settings_file
        self.settings = self.load_settings()

    def load_settings(self):
        if os.path.exists(self.settings_file):
            with open(self.settings_file, 'r') as f:
                return json.load(f)
        return self.get_default_settings()

    def save_settings(self):
        with open(self.settings_file, 'w') as f:
            json.dump(self.settings, f, indent=4)

    def get_default_settings(self):
        return {
            "font": {
                "family": "Arial",
                "size": 12,
                "color": "#000000"
            },
            "background_color": "#FFFFFF",
            "line_width": 80,
            "toc_font_size": 12,
            "show_thumbnails": True,
            "show_toc": True,
            "show_definition_tooltips": True,
            "cache_enabled": True,
            "recent_files": [],
            "layout": "Thumbnails | Content | ToC"
        }

    def get_font(self):
        font_settings = self.settings['font']
        font = QFont(font_settings['family'], font_settings['size'])
        return font

    def set_font(self, font):
        self.settings['font']['family'] = font.family()
        self.settings['font']['size'] = font.pointSize()
        self.save_settings()

    def get_font_color(self):
        return QColor(self.settings['font']['color'])

    def set_font_color(self, color):
        self.settings['font']['color'] = color.name()
        self.save_settings()

    def get_background_color(self):
        return QColor(self.settings['background_color'])

    def set_background_color(self, color):
        self.settings['background_color'] = color.name()
        self.save_settings()

    def get_line_width(self):
        return self.settings['line_width']

    def set_line_width(self, width):
        self.settings['line_width'] = width
        self.save_settings()

    def get_toc_font_size(self):
        return self.settings['toc_font_size']

    def set_toc_font_size(self, size):
        self.settings['toc_font_size'] = size
        self.save_settings()

    def get_show_thumbnails(self):
        return self.settings['show_thumbnails']

    def set_show_thumbnails(self, show):
        self.settings['show_thumbnails'] = show
        self.save_settings()

    def get_show_toc(self):
        return self.settings['show_toc']

    def set_show_toc(self, show):
        self.settings['show_toc'] = show
        self.save_settings()

    def get_show_definition_tooltips(self):
        return self.settings['show_definition_tooltips']

    def set_show_definition_tooltips(self, show):
        self.settings['show_definition_tooltips'] = show
        self.save_settings()

    def get_cache_enabled(self):
        return self.settings['cache_enabled']

    def set_cache_enabled(self, enabled):
        self.settings['cache_enabled'] = enabled
        self.save_settings()

    def get_recent_files(self):
        return self.settings['recent_files']

    def add_recent_file(self, file_path):
        if file_path in self.settings['recent_files']:
            self.settings['recent_files'].remove(file_path)
        self.settings['recent_files'].insert(0, file_path)
        self.settings['recent_files'] = self.settings['recent_files'][:10]  
        self.save_settings()

    def get_layout(self):
        return self.settings['layout']

    def set_layout(self, layout):
        self.settings['layout'] = layout
        self.save_settings()