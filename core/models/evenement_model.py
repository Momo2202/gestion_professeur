from django.db import models
from django.utils import timezone

class EvenementAgenda(models.Model):
    TYPE_EVENEMENT_CHOICES = (
        ('COURS', 'Cours'),
        ('REUNION', 'Réunion'),
        ('EXAMEN', 'Examen'),
        ('RENDEZVOUS', 'Rendez-vous'),
        ('AUTRE', 'Autre'),
    )

    titre = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    type_evenement = models.CharField(max_length=20, choices=TYPE_EVENEMENT_CHOICES, default='COURS')
    date_debut = models.DateTimeField()
    date_fin = models.DateTimeField()
    lieu = models.CharField(max_length=100, blank=True)
    rappel = models.BooleanField(default=False)
    date_creation = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['date_debut']
        verbose_name = "Événement d'agenda"
        verbose_name_plural = "Événements d'agenda"

    def __str__(self):
        return f"{self.titre} - {self.date_debut.strftime('%d/%m/%Y %H:%M')}"

    def est_en_cours(self):
        now = timezone.now()
        return self.date_debut <= now <= self.date_fin

    def est_passe(self):
        return timezone.now() > self.date_fin
