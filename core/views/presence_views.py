# presence_views.py
from datetime import datetime, date
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.utils.timezone import now
from django.db.models import Q, Count, Case, When, IntegerField
from django.core.paginator import Paginator
from core import models
from core.models import Classe, Etudiant, ProgrammationCours, Presence
from django.http import JsonResponse

def selectionner_classe_presence(request):
    """
    Affiche la liste des classes pour sélectionner avant de marquer les présences
    """
    universite_id = request.session.get("universite_id")
    annee_id = request.session.get("annee_academique_id")
    annexe_id = request.session.get("annexe_id")
    
    classes = Classe.objects.filter(active=True).select_related(
        'filiere__annexe__universite', 'annee'
    )
    
    # Filtrage par université
    if universite_id:
        classes = classes.filter(filiere__annexe__universite_id=universite_id)
    
    # Filtrage par année académique
    if annee_id:
        classes = classes.filter(annee_id=annee_id)
    
    # Filtrage par annexe
    if annexe_id:
        classes = classes.filter(filiere__annexe_id=annexe_id)
    
    # Statistiques
    total_classes = classes.count()
    
    return render(request, "presence/selectionner_classe.html", {
        "classes": classes,
        "total_classes": total_classes
    })

def programmations_par_classe(request, classe_id):
    """
    Affiche les programmations d'une classe spécifique pour marquer les présences
    """
    universite_id = request.session.get("universite_id")
    annee_id = request.session.get("annee_academique_id")
    annexe_id = request.session.get("annexe_id")
    
    # Vérifier les permissions d'accès à la classe
    classe_filters = Q(id=classe_id, active=True)
    if universite_id:
        classe_filters &= Q(filiere__annexe__universite_id=universite_id)
    if annee_id:
        classe_filters &= Q(annee_id=annee_id)
    if annexe_id:
        classe_filters &= Q(filiere__annexe_id=annexe_id)
    
    classe = get_object_or_404(Classe, classe_filters)
    
    # Récupérer les programmations de la classe avec statistiques
    programmations = ProgrammationCours.objects.filter(
        classe=classe, active=True
    ).select_related('cours').annotate(
        total_seances=Count('presences', distinct=True),
     ).order_by('-date_debut')
    
    # Statistiques pour l'en-tête
    total_programmations = programmations.count()
    total_seances = sum(prog.total_seances for prog in programmations)
    
    return render(request, "presence/programmations_classe.html", {
        "classe": classe,
        "programmations": programmations,
        "total_programmations": total_programmations,
        "total_seances": total_seances
    })

def modifier_presence(request):
    """
    Modifie le statut d'une présence
    """
    if request.method == "POST":
        presence_id = request.POST.get('presence_id')
        nouveau_statut = request.POST.get('statut') == 'present'
        
        try:
            presence = Presence.objects.get(id=presence_id)
            presence.present = nouveau_statut
            presence.save()
            
            messages.success(request, "Statut de présence modifié avec succès!")
            return JsonResponse({
                'success': True,
                'message': 'Statut modifié avec succès'
            })
        except Presence.DoesNotExist:
            messages.error(request, "Présence non trouvée.")
            return JsonResponse({
                'success': False,
                'message': 'Présence non trouvée'
            }, status=404)
    
    return JsonResponse({
        'success': False,
        'message': 'Méthode non autorisée'
    }, status=405)

def marquer_presence(request, prog_id):
    """
    Marque la présence pour une programmation spécifique avec date de séance
    """
    universite_id = request.session.get("universite_id")
    annee_id = request.session.get("annee_academique_id")
    annexe_id = request.session.get("annexe_id")
    
    # Vérifier les permissions d'accès à la programmation
    prog_filters = Q(id=prog_id, active=True)
    if universite_id:
        prog_filters &= Q(classe__filiere__annexe__universite_id=universite_id)
    if annee_id:
        prog_filters &= Q(classe__annee_id=annee_id)
    if annexe_id:
        prog_filters &= Q(classe__filiere__annexe_id=annexe_id)
    
    programmation = get_object_or_404(ProgrammationCours, prog_filters)
    
    # Récupérer les étudiants de la classe
    etudiants = Etudiant.objects.filter(
        classe=programmation.classe, 
        actif=True
    ).order_by('nom', 'prenom')
    
    # Date par défaut : aujourd'hui ou dernière date de présence
    date_seance_default = request.POST.get('date_seance', now().date().isoformat())
    
    if request.method == "POST":
        date_seance = request.POST.get('date_seance')
        if not date_seance:
            messages.error(request, "La date de la séance est obligatoire.")
            return redirect("marquer_presence", prog_id=prog_id)
        
        try:
            date_seance = datetime.strptime(date_seance, '%Y-%m-%d').date()
        except ValueError:
            messages.error(request, "Format de date invalide.")
            return redirect("marquer_presence", prog_id=prog_id)
        
        for etudiant in etudiants:
            present = request.POST.get(f"presence_{etudiant.id}") == "on"
            Presence.objects.update_or_create(
                etudiant=etudiant,
                programmation=programmation,
                date_seance=date_seance,
                defaults={'present': present}
            )
        
        messages.success(request, f"Présences enregistrées avec succès pour le {date_seance.strftime('%d/%m/%Y')} !")
        return redirect("programmations_par_classe", classe_id=programmation.classe.id)
    
    # Récupérer les dates de séance existantes pour suggestions
    dates_seances = Presence.objects.filter(
        programmation=programmation
    ).values_list('date_seance', flat=True).distinct().order_by('-date_seance')[:5]
    
    # Présences existantes pour la date par défaut
    try:
        date_default = datetime.strptime(date_seance_default, '%Y-%m-%d').date()
        presences_existantes = Presence.objects.filter(
            programmation=programmation,
            date_seance=date_default
        )
        presence_dict = {p.etudiant.id: p.present for p in presences_existantes}
    except (ValueError, TypeError):
        presence_dict = {}
        date_default = now().date()
    
    return render(request, "presence/marquer_presence.html", {
        "programmation": programmation,
        "etudiants": etudiants,
        "presence_dict": presence_dict,
        "dates_seances": dates_seances,
        "date_seance_default": date_default.isoformat(),
        "date_aujourdhui": now().date()
    })

def liste_presence(request, prog_id):
    """
    Affiche la liste de présence/absence pour une programmation spécifique
    """
    universite_id = request.session.get("universite_id")
    annee_id = request.session.get("annee_academique_id")
    annexe_id = request.session.get("annexe_id")
    
    # Vérifier les permissions d'accès à la programmation
    prog_filters = Q(id=prog_id, active=True)
    if universite_id:
        prog_filters &= Q(classe__filiere__annexe__universite_id=universite_id)
    if annee_id:
        prog_filters &= Q(classe__annee_id=annee_id)
    if annexe_id:
        prog_filters &= Q(classe__filiere__annexe_id=annexe_id)
    
    programmation = get_object_or_404(ProgrammationCours, prog_filters)
    
    # Récupérer les étudiants de la classe
    etudiants = Etudiant.objects.filter(
        classe=programmation.classe, 
        actif=True
    ).order_by('nom', 'prenom')
    
    # Récupérer toutes les dates de séance pour cette programmation
    dates_seance = Presence.objects.filter(
        programmation=programmation
    ).values_list('date_seance', flat=True).distinct().order_by('-date_seance')
    
    # Récupérer la date spécifique si fournie en paramètre
    date_specifique = request.GET.get('date')
    view_all = False
    
    if date_specifique == 'all':
        view_all = True
        date_specifique = None
    elif date_specifique:
        try:
            date_specifique = datetime.strptime(date_specifique, '%Y-%m-%d').date()
        except ValueError:
            date_specifique = None
            messages.error(request, "Format de date invalide.")
    
    # Si aucune date spécifique n'est fournie et on ne veut pas voir toutes les dates, utiliser la plus récente
    if not date_specifique and not view_all and dates_seance:
        date_specifique = dates_seance[0]
    
    # Préparer les données selon le mode d'affichage
    if view_all:
        # Mode "Toutes les dates" - récupérer toutes les présences groupées par date
        presences_par_date = {}
        for date in dates_seance:
            presences = Presence.objects.filter(
                programmation=programmation,
                date_seance=date
            ).select_related('etudiant')
            
            presences_par_date[date] = {}
            for presence in presences:
                presences_par_date[date][presence.etudiant.id] = presence
        
        # Calculer les statistiques globales pour le mode "all"
        total_presences = Presence.objects.filter(programmation=programmation).count()
        total_presents = Presence.objects.filter(programmation=programmation, present=True).count()
        total_absents = total_presences - total_presents
        taux_presence = (total_presents / total_presences * 100) if total_presences > 0 else 0
        
    else:
        # Mode date spécifique
        presences_par_date = {}
        if date_specifique:
            presences = Presence.objects.filter(
                programmation=programmation,
                date_seance=date_specifique
            ).select_related('etudiant')
        else:
            presences = Presence.objects.none()
        
        # Créer un dictionnaire pour vérifier rapidement si un étudiant est présent
        presence_dict = {}
        for presence in presences:
            presence_dict[presence.etudiant.id] = {
                'present': presence.present,
                'date_seance': presence.date_seance,
                'id': presence.id,
                'date_creation': presence.date_creation
            }
    
    # Calculer les statistiques globales
    total_etudiants = etudiants.count()
    
    if view_all:
        non_enregistres = 0  # Pas pertinent en mode "all"
    else:
        # Pour le mode date spécifique
        presents = sum(1 for p in presence_dict.values() if p['present'])
        absents = sum(1 for p in presence_dict.values() if not p['present'])
        non_enregistres = total_etudiants - len(presence_dict)
        taux_presence = (presents / total_etudiants * 100) if total_etudiants > 0 else 0
        total_presents = presents
        total_absents = absents
    
    context = {
        "programmation": programmation,
        "etudiants": etudiants,
        "dates_seance": dates_seance,
        "date_selected": 'all' if view_all else date_specifique,
        "statistiques": {
            "total": total_etudiants,
            "presents": total_presents,
            "absents": total_absents,
            "non_enregistres": non_enregistres,
            "taux_presence": taux_presence
        }
    }
    
    if view_all:
        context["presences_par_date"] = presences_par_date
    else:
        context["presence_dict"] = presence_dict
    
    return render(request, "presence/liste_presence.html", context)

def modifier_presence_ajax(request):
    """
    Modifie le statut d'une présence via AJAX
    """
    if request.method == "POST" and request.is_ajax():
        presence_id = request.POST.get('presence_id')
        nouveau_statut = request.POST.get('statut') == 'true'
        
        try:
            presence = Presence.objects.get(id=presence_id)
            presence.present = nouveau_statut
            presence.save()
            
            return JsonResponse({
                'success': True,
                'message': 'Statut modifié avec succès',
                'new_status': 'Présent' if nouveau_statut else 'Absent'
            })
        except Presence.DoesNotExist:
            return JsonResponse({
                'success': False,
                'message': 'Présence non trouvée'
            }, status=404)
    
    return JsonResponse({
        'success': False,
        'message': 'Méthode non autorisée'
    }, status=405)

def historique_absences(request):
    """
    Affiche l'historique des absences avec filtres avancés
    """
    universite_id = request.session.get("universite_id")
    annee_id = request.session.get("annee_academique_id")
    annexe_id = request.session.get("annexe_id")
    
    # Récupérer les classes accessibles
    classes_query = Classe.objects.filter(active=True)
    if universite_id:
        classes_query = classes_query.filter(filiere__annexe__universite_id=universite_id)
    if annee_id:
        classes_query = classes_query.filter(annee_id=annee_id)
    if annexe_id:
        classes_query = classes_query.filter(filiere__annexe_id=annexe_id)
    
    # Appliquer les filtres
    classe_filter = request.GET.get("classe")
    date_debut_filter = request.GET.get("date_debut")
    date_fin_filter = request.GET.get("date_fin")
    statut_filter = request.GET.get("statut")
    
    # Construire la requête de présence
    presences_query = Presence.objects.select_related(
        "etudiant", "programmation", "etudiant__classe", 
        "programmation__cours", "programmation__classe",
        "programmation__classe__filiere__annexe__universite"
    )
    
    if universite_id:
        presences_query = presences_query.filter(etudiant__classe__filiere__annexe__universite_id=universite_id)
    if annee_id:
        presences_query = presences_query.filter(programmation__classe__annee_id=annee_id)
    if annexe_id:
        presences_query = presences_query.filter(etudiant__classe__filiere__annexe_id=annexe_id)
    
    if classe_filter:
        presences_query = presences_query.filter(etudiant__classe_id=classe_filter)
    
    if date_debut_filter:
        presences_query = presences_query.filter(date_seance__gte=date_debut_filter)
    
    if date_fin_filter:
        presences_query = presences_query.filter(date_seance__lte=date_fin_filter)
    
    if statut_filter:
        if statut_filter == 'absent':
            presences_query = presences_query.filter(present=False)
        elif statut_filter == 'present':
            presences_query = presences_query.filter(present=True)
    
    # Statistiques
    total_presences = presences_query.count()
    total_absents = presences_query.filter(present=False).count()
    taux_absence = (total_absents / total_presences * 100) if total_presences > 0 else 0
    
    # Pagination
    paginator = Paginator(presences_query, 50)
    page_number = request.GET.get('page')
    presences_page = paginator.get_page(page_number)
    
    return render(request, "presence/historique_absences.html", {
        "classes": classes_query,
        "presences": presences_page,
        "total_presences": total_presences,
        "total_absents": total_absents,
        "taux_absence": taux_absence,
        "filters": {
            "classe": classe_filter,
            "date_debut": date_debut_filter,
            "date_fin": date_fin_filter,
            "statut": statut_filter
        }
    })

def exporter_presences(request):
    """
    Exporte les données de présence en Excel ou PDF
    """
    # Implémentation de l'export similaire au module Années Académiques
    pass