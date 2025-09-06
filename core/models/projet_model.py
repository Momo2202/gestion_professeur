# projet_model.py
from django.db import models
from core.models.programmation_cours_model import ProgrammationCours
from core.models.etudiant_model import Etudiant
import uuid

class Projet(models.Model):
    TYPE_CHOICES = (
        ('INDIVIDUEL', 'Individuel - Sujets différents'),
        ('INDIVIDUEL_COMMUN', 'Individuel - Même sujet'),
        ('GROUPE', 'Groupe - Sujet commun'),
        ('GROUPE_DIFFERENT', 'Groupe - Sujets différents'),
    )
    
    cours = models.ForeignKey(ProgrammationCours, on_delete=models.CASCADE, related_name='projets')
    titre = models.CharField(max_length=255)
    description = models.TextField()
    type_projet = models.CharField(max_length=20, choices=TYPE_CHOICES)
    date_creation = models.DateTimeField(auto_now_add=True)
    date_limite = models.DateTimeField()
    max_membres = models.PositiveIntegerField(default=1)
    fichier_sujet_general = models.FileField(upload_to='sujets_projets/general/', null=True, blank=True)
    
    def __str__(self):
        return f"{self.titre} - {self.cours}"
    
    def peut_avoir_sujets_differents(self):
        return self.type_projet in ['INDIVIDUEL', 'GROUPE_DIFFERENT']
    
    @property
    def est_en_cours(self):
        from django.utils import timezone
        return timezone.now() <= self.date_limite


def generate_unique_code():
    return uuid.uuid4().hex[:10].upper()

class SujetProjet(models.Model):
    projet = models.ForeignKey(Projet, on_delete=models.CASCADE, related_name='sujets')
    titre = models.CharField(max_length=255)
    description = models.TextField()
    fichier_sujet = models.FileField(upload_to='sujets_projets/individuels/', null=True, blank=True)
    code_unique = models.CharField(max_length=10, unique=True, default=generate_unique_code)
    assigne_a = models.ManyToManyField(Etudiant, blank=True, related_name='sujets_assignes')

    def __str__(self):
        return f"{self.titre} - {self.projet}"

class Groupe(models.Model):
    projet = models.ForeignKey(Projet, on_delete=models.CASCADE, related_name='groupes')
    nom = models.CharField(max_length=100)
    etudiants = models.ManyToManyField(Etudiant, related_name='groupes')
    sujet = models.ForeignKey(SujetProjet, on_delete=models.SET_NULL, null=True, blank=True, related_name='groupes_assignes')
    date_creation = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ('projet', 'nom')
    
    def __str__(self):
        return f"{self.nom} - {self.projet}"


class Soumission(models.Model):
    TYPE_SOUMISSION_CHOICES = (
        ('FICHIER', 'Soumission par fichier'),
        ('PRESENTATION', 'Présentation en classe'),
        ('ORAL', 'Examen oral'),
    )
    
    projet = models.ForeignKey(Projet, on_delete=models.CASCADE, related_name='soumissions')
    groupe = models.ForeignKey(Groupe, on_delete=models.CASCADE, null=True, blank=True)
    etudiant = models.ForeignKey(Etudiant, on_delete=models.CASCADE, null=True, blank=True)
    sujet = models.ForeignKey(SujetProjet, on_delete=models.SET_NULL, null=True, blank=True, related_name='soumissions')
    type_soumission = models.CharField(max_length=20, choices=TYPE_SOUMISSION_CHOICES, default='FICHIER')
    fichier_projet = models.FileField(upload_to='soumissions_projets/', null=True, blank=True)
    date_soumission = models.DateTimeField(auto_now_add=True)
    commentaires = models.TextField(blank=True)
    note = models.FloatField(null=True, blank=True)
    date_evaluation = models.DateTimeField(null=True, blank=True)
    reponse_prof = models.TextField(blank=True)  # Ajout du champ manquant
    
    class Meta:
        unique_together = [
            ('projet', 'groupe'),
            ('projet', 'etudiant'),
        ]
    
    def __str__(self):
        if self.groupe:
            return f"Soumission {self.groupe} - {self.projet}"
        return f"Soumission {self.etudiant} - {self.projet}"