from core.models.classe_model import Classe
from core.models.cours_model import Cours
from core.models.etudiant_model import Etudiant
from core.models.programmation_cours_model import ProgrammationCours
from core.models.universite_model import Universite
from core.models.demande_compte_model import DemandeCompte
from core.models.annee_model import AnneeAcademique
from core.models.annexe_model import Annexe
from core.models.filiere_model import Filiere
from core.models.message_model import Message
from core.views.auth_views import get_default_universite  # Ajoutez cette importation

def context_global(request):
    context = {}
    
    # 1. UNIVERSITÉ CONNECTÉE
    universite_id = request.session.get('universite_id')
    if not universite_id:
        universite = get_default_universite()
        if universite:
            request.session['universite_id'] = universite.id
            universite_id = universite.id
    
    if universite_id:
        try:
            context['universite_connectee'] = Universite.objects.get(id=universite_id, active=True)
        except Universite.DoesNotExist:
            universite = get_default_universite()
            if universite:
                request.session['universite_id'] = universite.id
                context['universite_connectee'] = universite
    
    # 2. ANNEXE CONNECTÉE - CORRECTION ICI
    annexe_id = request.session.get('annexe_id')
    context['annexe_connectee'] = None  # Par défaut à None
    
    if annexe_id:
        try:
            context['annexe_connectee'] = Annexe.objects.get(id=annexe_id, active=True)
        except Annexe.DoesNotExist:
            # Si l'annexe n'existe pas ou n'est pas active, la retirer de la session
            request.session['annexe_id'] = None
    
    # 3. Filtrer les annexes selon l'université connectée
    if universite_id:
        context['annexes'] = Annexe.objects.filter(
            universite_id=universite_id,
            active=True
        ).order_by('nom')
    
    # 3. ANNÉE ACADÉMIQUE CONNECTÉE ET LISTE DES ANNÉES
    annee_connectee = None
    annee_id = request.session.get('annee_academique_id')
    
    if annee_id:
        try:
            annee_connectee = AnneeAcademique.objects.get(id=annee_id, active=True)
        except AnneeAcademique.DoesNotExist:
            annee_connectee = None
            request.session['annee_academique_id'] = None
        
    context['annee_connectee'] = annee_connectee
    
    # Années académiques pour le switch - filtrées par annexe et université
    if universite_id:
        # Filtrer les années par les annexes de l'université
        context['annees_academiques'] = AnneeAcademique.objects.filter(
            annexe__universite_id=universite_id,
            active=True
        ).order_by('-date_debut')
    else:
        context['annees_academiques'] = AnneeAcademique.objects.filter(
            active=True
        ).order_by('-date_debut')
    
    # 4. COMPTEURS D'ARCHIVES (uniquement pour les professeurs)
    if request.user.is_authenticated and request.user.role == "PROFESSEUR":
        context['universites_desactivees_count'] = Universite.objects.filter(active=False).count()
        context['annexes_archives_count'] = Annexe.objects.filter(active=False).count()
        context['filieres_archives_count'] = Filiere.objects.filter(active=False).count()
        context['annees_archives_count'] = AnneeAcademique.objects.filter(active=False).count()
        context['classes_archives_count'] = Classe.objects.filter(active=False).count()
        context['cours_archives_count'] = Cours.objects.filter(active=False).count()
        context['etudiants_archives_count'] = Etudiant.objects.filter(actif=False).count()
        context['programmation_archives_count'] = ProgrammationCours.objects.filter(active=False).count()
    
    # 5. COMPTEUR DE MESSAGES NON LUS (pour tous les utilisateurs authentifiés)
    if request.user.is_authenticated:
        context['non_lus_count'] = Message.objects.filter(
            destinataire=request.user, 
            lu=False
        ).count()
    
    return context

def responsable_classe_info(request):
    classe_id = request.resolver_match.kwargs.get('classe_id')
    responsable_info = {}
    
    if classe_id:
        try:
            classe = Classe.objects.get(id=classe_id)
            if hasattr(classe, 'responsable'):
                responsable_info = {
                    'nom_complet': f"{classe.responsable.prenom} {classe.responsable.nom}",
                    'telephone': classe.responsable.telephone
                }
        except Classe.DoesNotExist:
            pass
            
    return {'responsable_info': responsable_info}