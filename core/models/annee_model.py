# annee_model.py
from django.db import models
from django.utils import timezone
from django.core.exceptions import ValidationError
from core.models.annexe_model import Annexe

class AnneeAcademique(models.Model):
    libelle = models.CharField(max_length=50)
    date_debut = models.DateField(default=timezone.now)
    annexe = models.ForeignKey(Annexe, on_delete=models.CASCADE, related_name="annees_academiques")
    active = models.BooleanField(default=False)
    date_creation = models.DateTimeField(auto_now_add=True)
    date_modification = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ('libelle', 'annexe')
        ordering = ['-date_debut']
    
    def __str__(self):
        return f"{self.libelle} - {self.annexe.nom} - {self.annexe.universite.nom}"
    
    def clean(self):
        # Validation pour éviter les doublons (même libellé dans la même annexe)
        if AnneeAcademique.objects.exclude(id=self.id).filter(
            libelle__iexact=self.libelle, 
            annexe=self.annexe,
            active=True
        ).exists():
            raise ValidationError(f"Une année académique avec le libellé '{self.libelle}' existe déjà pour cette annexe.")
    
    def save(self, *args, **kwargs):
        self.clean()
        # S'assurer qu'une seule année est active par annexe
        if self.active:
            AnneeAcademique.objects.filter(
                annexe=self.annexe,
                active=True
            ).exclude(id=self.id).update(active=False)
        super().save(*args, **kwargs)
    
    def soft_delete(self):
        """Désactiver l'année académique"""
        self.active = False
        self.save()
    
    def restore(self):
        """Restaurer l'année académique"""
        self.active = True
        self.save()