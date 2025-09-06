# cours_model.py
from django.db import models
from django.core.exceptions import ValidationError

class Cours(models.Model):
    titre = models.CharField(max_length=255, unique=True)
    active = models.BooleanField(default=True)
    date_creation = models.DateTimeField(auto_now_add=True)
    date_modification = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['titre']
        verbose_name_plural = "cours"

    def __str__(self):
        return self.titre
    
    def clean(self):
        # Validation pour éviter les doublons insensibles à la casse
        if Cours.objects.exclude(id=self.id).filter(titre__iexact=self.titre, active=True).exists():
            raise ValidationError(f"Un cours avec le titre '{self.titre}' existe déjà.")
    
    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)
    
    def soft_delete(self):
        """Désactiver le cours"""
        self.active = False
        self.save()
    
    def restore(self):
        """Restaurer le cours"""
        self.active = True
        self.save()