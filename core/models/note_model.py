# note_model.py
from django.db import models
from core.models.etudiant_model import Etudiant
from core.models.programmation_cours_model import ProgrammationCours

class Note(models.Model):
    etudiant = models.ForeignKey(Etudiant, on_delete=models.CASCADE, related_name="notes")
    cours = models.ForeignKey(ProgrammationCours, on_delete=models.CASCADE, related_name="notes")
    type_note = models.CharField(max_length=50)
    valeur = models.FloatField()
    max_valeur = models.FloatField(default=20)
    date_saisie = models.DateTimeField(auto_now_add=True)
    date_creation = models.DateTimeField(auto_now_add=True)


    class Meta:
        unique_together = ("etudiant", "cours", "type_note")

    def __str__(self):
        return f"{self.etudiant} - {self.cours} ({self.type_note}) : {self.valeur}/{self.max_valeur}"