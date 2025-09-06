# evaluation_model.py
from django.db import models
from .programmation_cours_model import ProgrammationCours
from .etudiant_model import Etudiant

class Evaluation(models.Model):
    TYPE_CHOICES = (
        ('QUIZ', 'Quiz'),
        ('QCM', 'QCM'),
    )
    titre = models.CharField(max_length=255)
    type_evaluation = models.CharField(max_length=10, choices=TYPE_CHOICES)
    cours = models.ForeignKey(ProgrammationCours, on_delete=models.CASCADE, related_name='evaluations')
    date_creation = models.DateField(auto_now_add=True)
    duree_minutes = models.PositiveIntegerField(null=True, blank=True)
    is_active = models.BooleanField(default=False)
    note_maximale = models.FloatField(default=20.0)
    
    def __str__(self):
        return f"{self.titre} ({self.type_evaluation})"


class Question(models.Model):
    TYPE_CHOICES = (
        ('QCM', 'QCM'),
        ('VRAI_FAUX', 'Vrai/Faux'),
        ('TEXTE', 'Réponse Libre'),
    )
    evaluation = models.ForeignKey(Evaluation, on_delete=models.CASCADE, related_name='questions')
    texte = models.TextField()
    type_question = models.CharField(max_length=20, choices=TYPE_CHOICES)

    def __str__(self):
        return f"{self.texte[:50]}..."


class Choix(models.Model):
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name='choix')
    texte = models.CharField(max_length=255)
    correct = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.texte} ({'Correct' if self.correct else 'Incorrect'})"


class ReponseEtudiant(models.Model):
    etudiant = models.ForeignKey(Etudiant, on_delete=models.CASCADE, related_name='reponses')
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name='reponses')
    choix = models.ForeignKey(Choix, on_delete=models.SET_NULL, null=True, blank=True)
    texte = models.TextField(blank=True, null=True)
    date_reponse = models.DateTimeField(auto_now_add=True)
    time_spent_seconds = models.IntegerField(default=0)
    tab_changes = models.IntegerField(default=0)
    is_cheating_suspected = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.etudiant} - {self.question}"