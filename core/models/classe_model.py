# classe_model.py
from django.db import models
from django.core.exceptions import ValidationError
from .filiere_model import Filiere
from .annee_model import AnneeAcademique

class Classe(models.Model):
    nom = models.CharField(max_length=100)
    filiere = models.ForeignKey(Filiere, on_delete=models.CASCADE, related_name="classes")
    annee = models.ForeignKey(AnneeAcademique, on_delete=models.CASCADE, related_name="classes")
    active = models.BooleanField(default=True)
    date_creation = models.DateTimeField(auto_now_add=True)
    date_modification = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['nom']

    def __str__(self):
        return f"{self.nom} - {self.filiere.nom} ({self.annee.libelle}) - {self.filiere.annexe.universite.nom}"
    
    def clean(self):
        # Validation pour éviter les doublons insensibles à la casse dans la même filière et année
        if Classe.objects.exclude(id=self.id).filter(
            nom__iexact=self.nom, 
            filiere=self.filiere,
            annee=self.annee,
            active=True
        ).exists():
            raise ValidationError(f"Une classe avec le nom '{self.nom}' existe déjà dans cette filière et année académique.")
    
    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)
    
    def soft_delete(self):
        """Désactiver la classe"""
        self.active = False
        self.save()
    
    def restore(self):
        """Restaurer la classe"""
        self.active = True
        self.save()