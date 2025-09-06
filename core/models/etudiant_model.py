# etudiant_model.py
from django.db import models
from django.conf import settings
from .classe_model import Classe

class Etudiant(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True,
        blank=True
    )
    prenom = models.CharField(max_length=100)
    nom = models.CharField(max_length=100)
    classe = models.ForeignKey(Classe, on_delete=models.CASCADE, related_name="etudiants")
    actif = models.BooleanField(default=True)
    date_creation = models.DateTimeField(auto_now_add=True)
    date_modification = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['nom', 'prenom']
        verbose_name = "Étudiant"
        verbose_name_plural = "Étudiants"

    def __str__(self):
        return f"{self.prenom} {self.nom} ({self.classe.nom if self.classe else 'Sans classe'})"
    
    def soft_delete(self):
        """Désactiver l'étudiant"""
        self.actif = False
        self.save()
    
    def restore(self):
        """Restaurer l'étudiant"""
        self.actif = True
        self.save()
    
    @property
    def email(self):
        return self.user.email if self.user else ""
    
    @property
    def full_name(self):
        return f"{self.prenom} {self.nom}"