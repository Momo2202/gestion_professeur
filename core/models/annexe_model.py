# annexe_model.py
from django.db import models
from django.core.exceptions import ValidationError
from .universite_model import Universite

class Annexe(models.Model):
    nom = models.CharField(max_length=255)
    localisation = models.CharField(max_length=255, blank=True, null=True)
    universite = models.ForeignKey(Universite, on_delete=models.CASCADE, related_name="annexes")
    active = models.BooleanField(default=True)
    date_creation = models.DateTimeField(auto_now_add=True)
    date_modification = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['nom']
        unique_together = ['nom', 'universite']

    def __str__(self):
        return f"{self.nom} - {self.universite.nom}"
    
    def clean(self):
        # Validation pour éviter les doublons (même nom dans la même université)
        if Annexe.objects.exclude(id=self.id).filter(
            nom__iexact=self.nom, 
            universite=self.universite,
            active=True
        ).exists():
            raise ValidationError(f"Une annexe avec le nom '{self.nom}' existe déjà pour cette université.")
    
    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)
    
    def soft_delete(self):
        self.active = False
        self.save()
    
    def restore(self):
        self.active = True
        self.save()