import os
from django import template

register = template.Library()

@register.filter
def filename_no_ext(value):
    """
    Retourne le nom du fichier sans chemin ni extension.
    Exemple: 'uploads/docs/cours1.pdf' -> 'cours1'
    """
    return os.path.splitext(os.path.basename(value))[0]

@register.filter
def get_item(dictionary, key):
    """ Récupère un élément d'un dictionnaire par sa clé """
    if dictionary and key in dictionary:
        return dictionary.get(key)
    return None


@register.filter
def split(value, delimiter):
    """Split a string by delimiter"""
    return value.split(delimiter)

@register.filter
def add(str1, str2):
    """Concatène deux chaînes"""
    return str(str1) + str(str2)

@register.filter
def startswith(value, arg):
    """Filtre personnalisé pour vérifier si une chaîne commence par une sous-chaîne donnée"""
    if value and arg:
        return value.startswith(arg)
    return False