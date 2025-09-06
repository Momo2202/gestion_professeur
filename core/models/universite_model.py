# universite_model.py
from django.db import models
from django.core.exceptions import ValidationError

class Universite(models.Model):
    nom = models.CharField(max_length=255, unique=True)
    adresse = models.CharField(max_length=255)
    active = models.BooleanField(default=True)
    date_creation = models.DateTimeField(auto_now_add=True)
    date_modification = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['nom']

    def __str__(self):
        return self.nom
    
    def clean(self):
        # Validation pour éviter les doublons insensibles à la casse
        if Universite.objects.exclude(id=self.id).filter(nom__iexact=self.nom, active=True).exists():
            raise ValidationError(f"Une université avec le nom '{self.nom}' existe déjà.")
    
    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)
    
    def soft_delete(self):
        self.active = False
        self.save()
    
    def restore(self):
        self.active = True
        self.save()