# presence_model.py
from django.db import models
from django.utils import timezone
from django.core.exceptions import ValidationError
from .etudiant_model import Etudiant
from .programmation_cours_model import ProgrammationCours

class Presence(models.Model):
    etudiant = models.ForeignKey(Etudiant, on_delete=models.CASCADE, related_name="presences")
    programmation = models.ForeignKey(ProgrammationCours, on_delete=models.CASCADE, related_name="presences")
    date_seance = models.DateField(null=True, blank=True)
    present = models.BooleanField(default=True)
    date_creation = models.DateTimeField(auto_now_add=True)
    date_modification = models.DateTimeField(auto_now=True)
    
    class Meta:
        constraints = [
        models.UniqueConstraint(
            fields=['etudiant', 'programmation', 'date_seance'],
            name='unique_presence_etudiant_programmation_date'
        )
    ]
    ordering = ['-date_seance', 'etudiant__nom']
    
    def __str__(self):
        return f"{self.etudiant} - {self.programmation} - {self.date_seance} ({'Présent' if self.present else 'Absent'})"
    
    def clean(self):
        # Validation pour éviter les doublons
        if Presence.objects.exclude(id=self.id).filter(
            etudiant=self.etudiant,
            programmation=self.programmation,
            date_seance=self.date_seance
        ).exists():
            raise ValidationError(f"Une présence pour cet étudiant existe déjà pour cette séance.")
    
    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)