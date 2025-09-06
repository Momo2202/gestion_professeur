# demande_compte_model.py
from django.db import models
from core.models.classe_model import Classe

class DemandeCompte(models.Model):
    prenom = models.CharField(max_length=100)
    nom = models.CharField(max_length=100)
    email = models.EmailField(unique=True)
    adresse = models.CharField(max_length=255)
    mot_de_passe = models.CharField(max_length=128, null=True)
    statut = models.CharField(
        max_length=20,
        choices=[('EN_ATTENTE','En attente'),('VALIDE','Validé'),('REFUSE','Refusé')],
        default='EN_ATTENTE'
    )
    classe = models.ForeignKey(Classe, on_delete=models.SET_NULL, null=True, blank=True)
    
    def __str__(self):
        return f"{self.prenom} {self.nom} - {self.email}"