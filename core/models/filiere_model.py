# filiere_model.py
from django.db import models
from django.core.exceptions import ValidationError
from .annexe_model import Annexe

class Filiere(models.Model):
    nom = models.CharField(max_length=255)
    description = models.TextField(blank=True, null=True)
    annexe = models.ForeignKey(Annexe, on_delete=models.CASCADE, related_name="filieres")
    active = models.BooleanField(default=True)
    date_creation = models.DateTimeField(auto_now_add=True)
    date_modification = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['nom']
        unique_together = ['nom', 'annexe']

    def __str__(self):
        return f"{self.nom} - {self.annexe.nom}"
    
    def clean(self):
        # Validation pour éviter les doublons (même nom dans la même annexe)
        if Filiere.objects.exclude(id=self.id).filter(
            nom__iexact=self.nom, 
            annexe=self.annexe,
            active=True
        ).exists():
            raise ValidationError(f"Une filière avec le nom '{self.nom}' existe déjà pour cette annexe.")
    
    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)
    
    def soft_delete(self):
        """Désactiver la filière"""
        self.active = False
        self.save()
    
    def restore(self):
        """Restaurer la filière"""
        self.active = True
        self.save()