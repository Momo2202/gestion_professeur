# reclamation_model.py
from django.db import models
from core.models.etudiant_model import Etudiant
from core.models.note_model import Note

class Reclamation(models.Model):
    STATUT_CHOICES = (
        ('EN_ATTENTE', 'En attente'),
        ('TRAITEE', 'Traitée'),
        ('REJETEE', 'Rejetée'),
    )
    
    etudiant = models.ForeignKey(Etudiant, on_delete=models.CASCADE, related_name="reclamations")
    note = models.ForeignKey(Note, on_delete=models.CASCADE, related_name="reclamations")
    message = models.TextField()
    date_reclamation = models.DateTimeField(auto_now_add=True)
    statut = models.CharField(max_length=20, choices=STATUT_CHOICES, default='EN_ATTENTE')
    reponse = models.TextField(blank=True)
    date_traitement = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['-date_reclamation']
    
    def __str__(self):
        return f"Réclamation de {self.etudiant} pour {self.note}"