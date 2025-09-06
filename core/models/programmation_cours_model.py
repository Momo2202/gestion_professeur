import datetime
from django.db import models
from django.core.exceptions import ValidationError
from django.db.models import Q
from .cours_model import Cours
from .classe_model import Classe

class Jour(models.TextChoices):
    LUNDI = 'Lundi', 'Lundi'
    MARDI = 'Mardi', 'Mardi'
    MERCREDI = 'Mercredi', 'Mercredi'
    JEUDI = 'Jeudi', 'Jeudi'
    VENDREDI = 'Vendredi', 'Vendredi'
    SAMEDI = 'Samedi', 'Samedi'

class ProgrammationCours(models.Model):
    cours = models.ForeignKey(Cours, on_delete=models.CASCADE, related_name="programmations")
    classe = models.ForeignKey(Classe, on_delete=models.CASCADE)
    date_debut = models.DateField()
    date_fin = models.DateField(null=True, blank=True)
    volume_horaire = models.PositiveIntegerField(help_text="Volume horaire total en heures")
    termine = models.BooleanField(default=False)
    active = models.BooleanField(default=True)
    date_creation = models.DateTimeField(auto_now_add=True)
    date_modification = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['date_debut']
        verbose_name_plural = "programmations de cours"
        indexes = [
            models.Index(fields=['termine', 'date_fin']),
            models.Index(fields=['classe', 'termine']),
        ]

    def __str__(self):
        jours = ", ".join([creneau.jour for creneau in self.creneaux.all()])
        return f"{self.cours.titre} - {self.classe.nom} ({jours})"

    def get_jours_list(self):
        return [creneau.jour for creneau in self.creneaux.all()]

    def marquer_termine(self):
        self.termine = True
        self.date_fin = datetime.date.today()
        self.save()

    def est_en_cours(self, date_reference=None):
        if not date_reference:
            date_reference = datetime.date.today()
        if self.termine and self.date_fin:
            return date_reference <= self.date_fin
        return True

    def soft_delete(self):
        self.active = False
        self.save()

    def restore(self):
        self.active = True
        self.save()

    def clean(self):
        # Vérifier qu'il y a au moins un créneau
        if not hasattr(self, 'creneaux') or self.creneaux.count() == 0:
            raise ValidationError("Veuillez ajouter au moins un créneau horaire")
        
        # Vérifier les conflits pour chaque créneau
        for creneau in self.creneaux.all():
            creneau.clean()  # Valider le créneau individuellement
            
            # Vérifier les conflits avec d'autres programmations
            conflits = CreneauHoraire.objects.exclude(programmation=self).filter(
                programmation__classe=self.classe,
                programmation__active=True,
                jour=creneau.jour,
                programmation__date_debut=self.date_debut
            ).filter(
                Q(heure_debut__lt=creneau.heure_fin, heure_fin__gt=creneau.heure_debut)
            )
            
            if conflits.exists():
                conflit = conflits.first()
                raise ValidationError({
                    '__all__': [
                        f"Conflit d'horaire le {creneau.jour} : "
                        f"Le cours '{conflit.programmation.cours.titre}' occupe déjà "
                        f"le créneau {conflit.heure_debut.strftime('%H:%M')}-"
                        f"{conflit.heure_fin.strftime('%H:%M')}"
                    ]
                })

class CreneauHoraire(models.Model):
    programmation = models.ForeignKey(ProgrammationCours, on_delete=models.CASCADE, related_name='creneaux')
    jour = models.CharField(max_length=10, choices=Jour.choices)
    heure_debut = models.TimeField()
    heure_fin = models.TimeField()
    
    class Meta:
        unique_together = ['programmation', 'jour']
        ordering = ['jour', 'heure_debut']

    def __str__(self):
        return f"{self.jour} {self.heure_debut}-{self.heure_fin}"

    def clean(self):
        # Valider que l'heure de fin est après l'heure de début
        if self.heure_debut >= self.heure_fin:
            raise ValidationError("L'heure de fin doit être après l'heure de début")
        
        # Durée minimum d'un cours (30 minutes)
        duree = datetime.datetime.combine(datetime.date.today(), self.heure_fin) - datetime.datetime.combine(datetime.date.today(), self.heure_debut)
        if duree.total_seconds() < 1800:  # 30 minutes en secondes
            raise ValidationError("La durée minimum d'un cours est de 30 minutes")