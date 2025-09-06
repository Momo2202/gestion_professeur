# ressource_model.py
from django.db import models
from .programmation_cours_model import ProgrammationCours
import datetime

class Ressource(models.Model):
    programmation = models.ForeignKey(
        ProgrammationCours,
        on_delete=models.CASCADE,
        related_name='ressources',
        null=True,
        blank=True
    )
    type_fichier = models.CharField(
        max_length=50,
        choices=[('PDF', 'PDF'), ('DOC', 'DOC'), ('VIDEO', 'VIDÉO')]
    )
    fichier = models.FileField(upload_to='ressources/', blank=True, null=True)
    url = models.URLField(blank=True, null=True)
    # Ajoutez ce champ
    date_creation = models.DateTimeField(auto_now_add=True, verbose_name="Date de création")

    def __str__(self):
        nom = self.fichier.name.rsplit('/', 1)[-1] if self.fichier else (self.url or "Ressource")
        return f"{nom} ({self.type_fichier})"