from django import template

register = template.Library()

@register.filter
def get_note_value(notes_dict, key):
    """Retourne la valeur d'une note depuis le dictionnaire"""
    return notes_dict.get(key, '')