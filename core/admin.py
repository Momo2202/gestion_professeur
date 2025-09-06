from django.contrib import admin

from core.models.annee_model import AnneeAcademique
from core.models.annexe_model import Annexe
from core.models.classe_model import Classe
from core.models.cours_model import Cours
from core.models.demande_compte_model import DemandeCompte
from core.models.demande_compte_model import DemandeCompte
from core.models.etudiant_model import Etudiant
from core.models.evaluation_model import Choix, Evaluation, Question, ReponseEtudiant
from core.models.evenement_model import EvenementAgenda
from core.models.filiere_model import Filiere
from core.models.note_model import Note
from core.models.presence_model import Presence
from core.models.programmation_cours_model import CreneauHoraire, ProgrammationCours
from core.models.projet_model import Groupe, Projet, Soumission, SujetProjet
from core.models.reclamation_model import Reclamation
from core.models.ressource_model import Ressource
from core.models.universite_model import Universite
from core.models.user_model import User

# Register your models here.
admin.site.register(Universite)
admin.site.register(AnneeAcademique)
admin.site.register(Annexe)
admin.site.register(Classe)
admin.site.register(Cours)
admin.site.register(DemandeCompte)
admin.site.register(Etudiant)
admin.site.register(Filiere)
admin.site.register(Evaluation)
admin.site.register(Question)
admin.site.register(Choix)
admin.site.register(ReponseEtudiant)
admin.site.register(EvenementAgenda)
admin.site.register(Note)
admin.site.register(Presence)
admin.site.register(ProgrammationCours)
admin.site.register(CreneauHoraire)
admin.site.register(Projet)
admin.site.register(SujetProjet)
admin.site.register(Groupe)
admin.site.register(Soumission)
admin.site.register(Reclamation)
admin.site.register(Ressource)
admin.site.register(User)


