from datetime import datetime, timedelta
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.http import HttpResponseForbidden
from core.models.cours_model import Cours
from core.models.classe_model import Classe
from core.models.programmation_cours_model import CreneauHoraire, Jour, ProgrammationCours
from django.utils import timezone as dj_timezone
from django.db.models import Q


def programmation_list(request):
    if request.user.role != "PROFESSEUR":
        return redirect('login')

    universite_id = request.session.get('universite_id')
    annexe_id = request.session.get('annexe_id')
    annee_id = request.session.get('annee_academique_id')

    # Programmations actives
    programmations = ProgrammationCours.objects.filter(active=True).select_related(
        'cours', 'classe__filiere__annexe__universite', 'classe__annee'
    )

    if universite_id:
        programmations = programmations.filter(classe__filiere__annexe__universite_id=universite_id)
    if annexe_id:
        programmations = programmations.filter(classe__filiere__annexe_id=annexe_id)
    if annee_id:
        programmations = programmations.filter(classe__annee_id=annee_id)

    # Filtres GET
    filiere_id = request.GET.get('filiere')
    annexe_filter_id = request.GET.get('annexe')
    annee_filter_id = request.GET.get('annee')

    if filiere_id and filiere_id != "0":
        programmations = programmations.filter(classe__filiere_id=int(filiere_id))
    if annexe_filter_id and annexe_filter_id != "0":
        programmations = programmations.filter(classe__filiere__annexe_id=int(annexe_filter_id))
    if annee_filter_id and annee_filter_id != "0":
        programmations = programmations.filter(classe__annee_id=int(annee_filter_id))

    # Statistiques
    total_programmations = programmations.count()

    # Préparer filtres uniques
    filieres = Classe.objects.filter(active=True)
    annexes = set()
    annees = set()

    if universite_id:
        filieres = filieres.filter(filiere__annexe__universite_id=universite_id)
    if annexe_id:
        filieres = filieres.filter(filiere__annexe_id=annexe_id)

    unique_filieres = []
    for c in filieres.select_related('filiere__annexe'):
        if c.filiere not in unique_filieres:
            unique_filieres.append(c.filiere)
        annexes.add(c.filiere.annexe)
        annees.add(c.annee)
    
    programmations = ProgrammationCours.objects.filter(
        active=True, 
     ).select_related(
        'cours', 'classe__filiere__annexe__universite', 'classe__annee'
    )

    return render(request, 'programmation/programmation_list.html', {
        'programmations': programmations,
        'total_programmations': total_programmations,
        'filieres': unique_filieres,
        'annexes': list(annexes),
        'annees': list(annees),
    })


def programmation_detail(request, pk):
    if request.user.role != "PROFESSEUR":
        return redirect('login')
    
    programmation = get_object_or_404(ProgrammationCours, pk=pk)
    return render(request, 'programmation/programmation_detail.html', {'programmation': programmation})

def programmation_create(request):
    if request.user.role != "PROFESSEUR":
        return redirect('login')
    
    universite_id = request.session.get('universite_id')
    annexe_id = request.session.get('annexe_id')
    cours_list = Cours.objects.filter(active=True)
    
    classes = Classe.objects.filter(active=True).select_related('filiere__annexe')
    if universite_id:
        classes = classes.filter(filiere__annexe__universite_id=universite_id)
    if annexe_id:
        classes = classes.filter(filiere__annexe_id=annexe_id)
    
    if request.method == 'POST':
        cours_id = request.POST.get('cours')
        classe_id = request.POST.get('classe')
        jours_selectionnes = request.POST.getlist('jours')
        date_debut = request.POST.get('date_debut')
        heure_debut = request.POST.get('heure_debut')
        heure_fin = request.POST.get('heure_fin')
        volume_horaire = request.POST.get('volume_horaire')

        try:
            cours = get_object_or_404(Cours, id=cours_id)
            classe = get_object_or_404(Classe, id=classe_id)

            # Créer une seule programmation avec tous les jours
            programmation = ProgrammationCours(
                cours=cours,
                classe=classe,
                jours=",".join(jours_selectionnes),  # Convertir la liste en string
                date_debut=date_debut,
                heure_debut=heure_debut,
                heure_fin=heure_fin,
                volume_horaire=volume_horaire
            )
            programmation.full_clean()
            programmation.save()

            messages.success(
                request,
                f"La programmation du cours '{cours.titre}' pour la classe '{classe.nom}' a été créée avec succès ✅"
            )
            return redirect('programmation_list')

        except ValidationError as e:
            messages.error(request, f"Erreur de validation: {str(e)}")
        except Exception as e:
            messages.error(request, f"Une erreur s'est produite: {str(e)}")
    
    return render(request, 'programmation/programmation_form.html', {
        'cours_list': cours_list,
        'classes': classes,
        'jours': Jour.choices
    })

def programmation_create_for_class(request, class_id=None):
    if request.user.role != "PROFESSEUR":
        return redirect('login')
    
    classe = None
    if class_id:
        classe = get_object_or_404(Classe, id=class_id)
    
    universite_id = request.session.get('universite_id')
    annexe_id = request.session.get('annexe_id')
    
    cours_list = Cours.objects.filter(active=True)
    classes = Classe.objects.filter(active=True).select_related('filiere__annexe')
    
    if universite_id:
        classes = classes.filter(filiere__annexe__universite_id=universite_id)
    if annexe_id:
        classes = classes.filter(filiere__annexe_id=annexe_id)

    if request.method == 'POST':
        cours_id = request.POST.get('cours')
        classe_id = request.POST.get('classe')
        date_debut = request.POST.get('date_debut')
        volume_horaire = request.POST.get('volume_horaire')
        
        try:
            cours = get_object_or_404(Cours, id=cours_id)
            classe = get_object_or_404(Classe, id=classe_id)
            
            # Créer la programmation de base
            programmation = ProgrammationCours(
                cours=cours,
                classe=classe,
                date_debut=date_debut,
                volume_horaire=volume_horaire
            )
            
            # Sauvegarder d'abord pour avoir un ID
            programmation.save()
            
            # Récupérer tous les jours cochés
            jours_selectionnes = []
            for jour in Jour.values:
                if request.POST.get(f'jours_active_{jour}'):
                    jours_selectionnes.append(jour)
            
            # Vérifier qu'au moins un jour est sélectionné
            if not jours_selectionnes:
                messages.error(request, "Veuillez sélectionner au moins un jour")
                programmation.delete()
                return render(request, 'programmation/programmation_form.html', {
                    'cours_list': cours_list,
                    'classes': classes,
                    'prefilled_class': classe,
                    'jours': Jour.choices,
                    'form_data': request.POST
                })
            
            # Ajouter les créneaux horaires pour chaque jour sélectionné
            for jour in jours_selectionnes:
                debut = request.POST.get(f'debut_{jour}')
                fin = request.POST.get(f'fin_{jour}')
                
                # Vérifier que les horaires sont renseignés
                if not debut or not fin:
                    messages.error(request, f"Veuillez renseigner les horaires pour le {jour}")
                    programmation.delete()
                    return render(request, 'programmation/programmation_form.html', {
                        'cours_list': cours_list,
                        'classes': classes,
                        'prefilled_class': classe,
                        'jours': Jour.choices,
                        'form_data': request.POST
                    })
                
                # Créer le créneau horaire
                creneau = CreneauHoraire(
                    programmation=programmation,
                    jour=jour,
                    heure_debut=debut,
                    heure_fin=fin
                )
                creneau.full_clean()
                creneau.save()
            
            # Valider l'ensemble de la programmation
            programmation.full_clean()
            programmation.save()
                
            messages.success(
                request,
                f"La programmation du cours '{cours.titre}' pour la classe '{classe.nom}' a été créée avec succès ✅"
            )
            return redirect('programmation_class_detail', class_id=classe.id)
            
        except ValidationError as e:
            messages.error(request, f"Erreur de validation: {e}")
            if 'programmation' in locals():
                programmation.delete()  # Supprimer la programmation incomplète
            
            # Retourner les données du formulaire pour pré-remplir
            return render(request, 'programmation/programmation_form.html', {
                'cours_list': cours_list,
                'classes': classes,
                'prefilled_class': classe,
                'jours': Jour.choices,
                'form_data': request.POST
            })
            
        except Exception as e:
            messages.error(request, f"Une erreur s'est produite: {str(e)}")
            if 'programmation' in locals():
                programmation.delete()
            
            return render(request, 'programmation/programmation_form.html', {
                'cours_list': cours_list,
                'classes': classes,
                'prefilled_class': classe,
                'jours': Jour.choices,
                'form_data': request.POST
            })

    return render(request, 'programmation/programmation_form.html', {
        'cours_list': cours_list,
        'classes': classes,
        'prefilled_class': classe,
        'jours': Jour.choices
    })

def programmation_update(request, pk):
    if request.user.role != "PROFESSEUR":
        return redirect('login')
    
    universite_id = request.session.get('universite_id')
    annexe_id = request.session.get('annexe_id')
    
    programmation = get_object_or_404(ProgrammationCours, pk=pk)
    cours_list = Cours.objects.filter(active=True)
    
    # Filtrer les classes par université et annexe
    classes = Classe.objects.filter(active=True).select_related('filiere__annexe')
    if universite_id:
        classes = classes.filter(filiere__annexe__universite_id=universite_id)
    
    if annexe_id:
        classes = classes.filter(filiere__annexe_id=annexe_id)

    if request.method == 'POST':
        cours_id = request.POST.get('cours')
        classe_id = request.POST.get('classe')
        jour = request.POST.get('jour')
        date_debut = request.POST.get('date_debut')
        heure_debut = request.POST.get('heure_debut')
        heure_fin = request.POST.get('heure_fin')
        volume_horaire = request.POST.get('volume_horaire')
        
        try:
            programmation.cours = get_object_or_404(Cours, id=cours_id)
            programmation.classe = get_object_or_404(Classe, id=classe_id)
            programmation.jour = jour
            programmation.date_debut = date_debut
            programmation.heure_debut = heure_debut
            programmation.heure_fin = heure_fin
            programmation.volume_horaire = volume_horaire
            
            programmation.full_clean()  # Valider avant sauvegarde
            programmation.save()
            
            messages.success(
                request,
                f"La programmation du cours '{programmation.cours.titre}' pour la classe '{programmation.classe.nom}' a été mise à jour avec succès ✅"
            )
            return redirect('programmation_list')
        except ValidationError as e:
            messages.error(request, f"Erreur de validation: {str(e)}")
        except Exception as e:
            messages.error(request, f"Une erreur s'est produite: {str(e)}")

    return render(request, 'programmation/programmation_form.html', {
        'programmation': programmation,
        'cours_list': cours_list,
        'classes': classes,
        'jours': Jour.choices
    })

def programmation_delete(request, pk):
    if request.user.role != "PROFESSEUR":
        return redirect('login')
    
    programmation = get_object_or_404(ProgrammationCours, pk=pk)
    programmation.soft_delete()
    messages.success(request, f"La programmation a été désactivée avec succès ✅")
    return redirect('programmation_class_detail', class_id=programmation.classe.id)

def programmation_archives(request):
    if request.user.role != "PROFESSEUR":
        return redirect('login')
    
    universite_id = request.session.get('universite_id')
    annexe_id = request.session.get('annexe_id')
    
    programmations = ProgrammationCours.objects.filter(active=False).select_related(
        'cours', 'classe__filiere__annexe__universite', 'classe__annee'
    )
    
    if universite_id:
        programmations = programmations.filter(classe__filiere__annexe__universite_id=universite_id)
    
    if annexe_id:
        programmations = programmations.filter(classe__filiere__annexe_id=annexe_id)
    
    # Statistiques pour les archives
    total_archives = programmations.count()
    
    return render(request, 'programmation/programmation_archives.html', {
        'programmations': programmations,
        'total_archives': total_archives
    })

def programmation_restore(request, pk):
    if request.user.role != "PROFESSEUR":
        return redirect('login')
    
    programmation = get_object_or_404(ProgrammationCours, pk=pk)
    
    try:
        programmation.restore()
        messages.success(request, f"La programmation a été restaurée avec succès ✅")
    except ValidationError as e:
        messages.error(request, f"Impossible de restaurer : {str(e)}")
    
    return redirect('programmation_archives')

def programmation_by_class(request):
    """
    Nouvelle vue pour afficher la liste des classes avec un bouton "Voir programmations"
    """
    if request.user.role != "PROFESSEUR":
        return redirect('login')
    
    universite_id = request.session.get('universite_id')
    annee_id = request.session.get('annee_academique_id')
    annexe_id = request.session.get('annexe_id')
    
    # Charger seulement les classes actives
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

    # Filtres GET
    filiere_id = request.GET.get('filiere')
    annexe_filter_id = request.GET.get('annexe')
    annee_filter_id = request.GET.get('annee')

    if filiere_id and filiere_id != "0":
        classes = classes.filter(filiere_id=int(filiere_id))
    if annexe_filter_id and annexe_filter_id != "0":
        classes = classes.filter(filiere__annexe_id=int(annexe_filter_id))
    if annee_filter_id and annee_filter_id != "0":
        classes = classes.filter(annee_id=int(annee_filter_id))

    # Préparer les données pour les filtres
    filieres_query = Classe.objects.filter(active=True).select_related('filiere__annexe')
    if universite_id:
        filieres_query = filieres_query.filter(filiere__annexe__universite_id=universite_id)
    
    if annexe_id:
        filieres_query = filieres_query.filter(filiere__annexe_id=annexe_id)
    
    seen_filiere_noms = set()
    unique_filieres = []
    for c in filieres_query:
        if c.filiere.nom not in seen_filiere_noms:
            seen_filiere_noms.add(c.filiere.nom)
            unique_filieres.append(c.filiere)

    seen_annexes = set()
    unique_annexes = []
    for c in filieres_query:
        annexe_obj = c.filiere.annexe
        key = (annexe_obj.nom, annexe_obj.universite.id)
        if key not in seen_annexes:
            seen_annexes.add(key)
            unique_annexes.append(annexe_obj)

    annees_query = Classe.objects.filter(active=True).select_related('annee')
    if universite_id:
        annees_query = annees_query.filter(filiere__annexe__universite_id=universite_id)
    
    if annexe_id:
        annees_query = annees_query.filter(filiere__annexe_id=annexe_id)
    
    seen_annees = set()
    unique_annees = []
    for c in annees_query:
        if c.annee.id not in seen_annees:
            seen_annees.add(c.annee.id)
            unique_annees.append(c.annee)

    total_classes = classes.count()

    return render(request, 'programmation/programmation_by_class.html', {
        'classes': classes,
        'filieres': unique_filieres,
        'annexes': unique_annexes,
        'annees': unique_annees,
        'total_classes': total_classes,
    })

def programmation_class_detail(request, class_id):
    if request.user.role != "PROFESSEUR":
        return redirect('login')
    
    classe = get_object_or_404(Classe, id=class_id)
    
    programmations = ProgrammationCours.objects.filter(
        classe=classe,
        active=True,
    ).select_related('cours')

    total_programmations = programmations.count()

    return render(request, 'programmation/programmation_class_detail.html', {
        'classe': classe,
        'programmations': programmations,
        'total_programmations': total_programmations
    })
    

def emploi_du_temps(request, classe_id=None):
    if request.user.role != "PROFESSEUR":
        return redirect('login')

    semaine_str = request.GET.get('semaine')
    if semaine_str:
        date_reference = datetime.strptime(semaine_str, '%Y-%m-%d').date()
    else:
        date_reference = dj_timezone.now().date()
    
    lundi = date_reference - timedelta(days=date_reference.weekday())
    dimanche = lundi + timedelta(days=6)  # Fin de la semaine

    if classe_id:
        classe = get_object_or_404(Classe, id=classe_id)
        programmations = ProgrammationCours.objects.filter(
            classe=classe,
            active=True
        ).prefetch_related('creneaux').filter(
            # Modules non terminés OU terminés mais avec date_fin dans la semaine
            Q(termine=False, date_debut__lte=dimanche) |  # Non terminés et début avant fin de semaine
            Q(termine=True, date_fin__gte=lundi, date_debut__lte=dimanche)  # Terminés mais dans la période
        ).select_related('cours', 'classe__filiere__annexe__universite')
    else:
        programmations = ProgrammationCours.objects.filter(active=True).prefetch_related('creneaux').filter(
            Q(termine=False, date_debut__lte=dimanche) |
            Q(termine=True, date_fin__gte=lundi, date_debut__lte=dimanche)
        ).select_related('cours', 'classe__filiere__annexe__universite')

    jours_semaine = [lundi + timedelta(days=i) for i in range(7)]

    # Mapper les jours de la semaine aux index (0=Lundi, 1=Mardi, etc.)
    jour_to_index = {
        'Lundi': 0, 'Mardi': 1, 'Mercredi': 2, 
        'Jeudi': 3, 'Vendredi': 4, 'Samedi': 5
    }

    # Filtrer pour n'afficher que les programmations valides pour chaque jour
    emploi_par_jour = {i: [] for i in range(7)}
    
    for prog in programmations:
        for creneau in prog.creneaux.all():
            jour_index = jour_to_index.get(creneau.jour)
            if jour_index is not None:
                jour_date = lundi + timedelta(days=jour_index)
                
                # Vérifier si la programmation est active à cette date précise
                if ((not prog.termine or prog.date_fin >= jour_date) and 
                    prog.date_debut <= jour_date):
                    # Ajouter le créneau à l'emploi du temps
                    emploi_par_jour[jour_index].append({
                        'programmation': prog,
                        'creneau': creneau
                    })
    
    creneaux_horaires = [
        ('08:00', '09:45'), ('10:00', '12:00'), ('12:15', '14:15'),
        ('14:30', '16:00'), ('17:00', '20:00'), ('20:15', '22:00')
    ]

    return render(request, 'programmation/emploi_du_temps.html', {
        'emploi_par_jour': emploi_par_jour,
        'jours_semaine': jours_semaine,
        'creneaux_horaires': creneaux_horaires,
        'classe': get_object_or_404(Classe, id=classe_id) if classe_id else None,
        'programmations': programmations,
        'semaine_courante': lundi,
        'semaine_precedente': lundi - timedelta(days=7),
        'semaine_suivante': lundi + timedelta(days=7),
    })


def programmation_terminer(request, pk):
    if request.user.role != "PROFESSEUR":
        return redirect('login')
    
    programmation = get_object_or_404(ProgrammationCours, pk=pk)
    
    if request.method == 'POST':
        try:
            programmation.marquer_termine()
            messages.success(request, f"Le module '{programmation.cours.titre}' a été marqué comme terminé ✅")
        except Exception as e:
            messages.error(request, f"Erreur: {str(e)}")
    
    class_id = request.POST.get('class_id')
    if class_id:
        return redirect('programmation_class_detail', class_id=class_id)
    return redirect('programmation_by_class')