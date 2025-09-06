# projet_views.py
from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.db import transaction
from django.urls import reverse
from core.models import ProgrammationCours, Etudiant
from core.models.annexe_model import Annexe
from core.models.classe_model import Classe
from core.models.note_model import Note
from core.models.projet_model import Projet, Groupe, Soumission, SujetProjet
from django.utils import timezone

from core.models.universite_model import Universite

def choisir_cours_projet(request):
    """Choisir un cours pour gérer les projets avec filtrage"""
    universite_id = request.session.get('universite_id')
    annee_id = request.session.get('annee_academique_id')
    annexe_id = request.session.get('annexe_id')
    
    cours_programmes = ProgrammationCours.objects.select_related(
        "cours", "classe", "classe__filiere", "classe__filiere__annexe"
    )
    
    if universite_id:
        cours_programmes = cours_programmes.filter(
            classe__filiere__annexe__universite_id=universite_id
        )
    
    if annee_id:
        cours_programmes = cours_programmes.filter(
            classe__annee_id=annee_id
        )
    
    if annexe_id:
        cours_programmes = cours_programmes.filter(
            classe__filiere__annexe_id=annexe_id
        )
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        data = []
        for cours in cours_programmes:
            data.append({
                'id': cours.id,
                'titre': cours.cours.titre,
                'classe_nom': cours.classe.nom,
                'filiere_nom': cours.classe.filiere.nom,
                'annexe_nom': cours.classe.filiere.annexe.nom,
                'url': reverse('liste_projets', args=[cours.id])
            })
        return JsonResponse({'cours': data})
    
    return render(request, "projet/choisir_cours.html", {
        "cours_programmes": cours_programmes
    })

def liste_projets(request, cours_id):
    """Liste des projets pour un cours spécifique"""
    cours = get_object_or_404(ProgrammationCours, id=cours_id)
    projets = Projet.objects.filter(cours=cours).prefetch_related('soumissions', 'groupes')
    
    # Variable pour stocker le groupe de l'étudiant (si applicable)
    groupes_etudiant = {}
    
    for projet in projets:
        projet.nb_sujets = projet.sujets.count()
        projet.etudiants_avec_sujet = Etudiant.objects.filter(
            classe=projet.cours.classe,
            sujets_assignes__projet=projet
        ).count()
        projet.etudiants_total = Etudiant.objects.filter(
            classe=projet.cours.classe
        ).count()
        
        # Ajouter le statut de soumission pour les étudiants seulement
        if request.user.role == "ETUDIANT":
            etudiant = getattr(request.user, 'etudiant', None)
            if etudiant:
                if projet.type_projet.startswith('GROUPE'):
                    groupe = Groupe.objects.filter(projet=projet, etudiants=etudiant).first()
                    projet.deja_soumis = Soumission.objects.filter(projet=projet, groupe=groupe).exists() if groupe else False
                    # Stocker le groupe dans le dictionnaire
                    groupes_etudiant[projet.id] = groupe
                else:
                    projet.deja_soumis = Soumission.objects.filter(projet=projet, etudiant=etudiant).exists()
                    # Pour les projets individuels avec sujets différents, récupérer le sujet assigné
                    if projet.type_projet == 'INDIVIDUEL':
                        sujet_assigné = SujetProjet.objects.filter(projet=projet, assigne_a=etudiant).first()
                        groupes_etudiant[projet.id] = sujet_assigné
    
    return render(request, "projet/liste_projets.html", {
        "cours": cours,
        "projets": projets,
        "groupes_etudiant": groupes_etudiant,
        "user_role": request.user.role  # Ajouter le rôle de l'utilisateur
    })


def former_groupes(request, projet_id):
    """Former des groupes pour un projet"""
    projet = get_object_or_404(Projet, id=projet_id)
    etudiants = Etudiant.objects.filter(classe=projet.cours.classe)
    
    if request.method == "POST":
        nom_groupe = request.POST.get('nom_groupe')
        etudiants_selectionnes = request.POST.getlist('etudiants')
        
        if not nom_groupe:
            messages.error(request, "Veuillez saisir un nom de groupe")
            return redirect('former_groupes', projet_id=projet.id)
        
        if len(etudiants_selectionnes) > projet.max_membres:
            messages.error(request, f"Maximum {projet.max_membres} membres par groupe")
            return redirect('former_groupes', projet_id=projet.id)
        
        with transaction.atomic():
            groupe = Groupe.objects.create(projet=projet, nom=nom_groupe)
            for etudiant_id in etudiants_selectionnes:
                etudiant = Etudiant.objects.get(id=etudiant_id)
                groupe.etudiants.add(etudiant)
        
        messages.success(request, f"Groupe '{nom_groupe}' créé avec succès ✅")
        return redirect('gerer_groupes', projet_id=projet.id)
    
    return render(request, "projet/former_groupes.html", {
        "projet": projet,
        "etudiants": etudiants
    })

def gerer_groupes(request, projet_id):
    """Gérer les groupes d'un projet"""
    projet = get_object_or_404(Projet, id=projet_id)
    groupes = Groupe.objects.filter(projet=projet).prefetch_related('etudiants')
    return render(request, "projet/gerer_groupes.html", {
        "projet": projet,
        "groupes": groupes
    })

def noter_projets(request, projet_id):
    """Noter TOUS les étudiants/groupes du projet, même sans soumission"""
    projet = get_object_or_404(Projet, id=projet_id)
    
    evaluations = []
    
    if projet.type_projet.startswith('GROUPE'):
        groupes = Groupe.objects.filter(projet=projet).prefetch_related('etudiants', 'sujet')
        for groupe in groupes:
            soumission = Soumission.objects.filter(projet=projet, groupe=groupe).first()
            evaluations.append({
                'type': 'groupe',
                'groupe': groupe,
                'sujet': groupe.sujet,
                'soumission': soumission,
                'element_id': groupe.id
            })
    else:
        etudiants = Etudiant.objects.filter(classe=projet.cours.classe)
        for etudiant in etudiants:
            sujet = SujetProjet.objects.filter(projet=projet, assigne_a=etudiant).first()
            soumission = Soumission.objects.filter(projet=projet, etudiant=etudiant).first()
            evaluations.append({
                'type': 'etudiant',
                'etudiant': etudiant,
                'sujet': sujet,
                'soumission': soumission,
                'element_id': etudiant.id
            })
    
    if request.method == "POST":
        print("Début du traitement POST")
        
        for evaluation in evaluations:
            if 'groupe' in evaluation:
                # Pour les groupes - traiter chaque étudiant individuellement
                groupe = evaluation['groupe']
                
                # Note globale du groupe
                note_groupe_value = request.POST.get(f'note_groupe_{groupe.id}')
                commentaire_groupe_value = request.POST.get(f'commentaire_groupe_{groupe.id}', '')
                
                # Traiter chaque étudiant du groupe
                for etudiant in groupe.etudiants.all():
                    note_field = f'note_etudiant_{etudiant.id}'
                    commentaire_field = f'commentaire_etudiant_{etudiant.id}'
                    
                    note_value = request.POST.get(note_field)
                    commentaire_value = request.POST.get(commentaire_field, '')
                    
                    if note_value and note_value.strip():
                        try:
                            note_float = float(note_value)
                            
                            # CORRECTION : Utiliser le titre du projet pour tous
                            Note.objects.update_or_create(
                                etudiant=etudiant,
                                cours=projet.cours,
                                type_note=f"PROJET_{projet.titre}",  # ← Même format que pour les groupes
                                defaults={
                                    'valeur': note_float, 
                                    'max_valeur': 20
                                }
                            )
                            
                            print(f"Note enregistrée pour {etudiant}: {note_float}")
                            
                        except ValueError as e:
                            print(f"Erreur conversion note pour {etudiant}: {e}")
                            continue
                
                # ENREGISTRER LA NOTE GLOBALE DU GROUPE
                if note_groupe_value and note_groupe_value.strip():
                    try:
                        note_groupe_float = float(note_groupe_value)
                        
                        # Créer/mettre à jour une soumission pour le groupe entier
                        soumission_groupe, created = Soumission.objects.update_or_create(
                            projet=projet,
                            groupe=groupe,
                            defaults={
                                'type_soumission': 'PRESENTATION',
                                'sujet': evaluation.get('sujet'),
                                'note': note_groupe_float,
                                'reponse_prof': commentaire_groupe_value,
                                'date_evaluation': timezone.now()
                            }
                        )
                        
                        print(f"Soumission groupe {'créée' if created else 'mise à jour'} pour {groupe.nom}")
                        
                    except ValueError as e:
                        print(f"Erreur conversion note groupe: {e}")
                    except Exception as e:
                        print(f"Erreur lors de l'enregistrement du groupe: {e}")
                else:
                    # Si aucune note globale n'est fournie, supprimer la soumission existante
                    Soumission.objects.filter(projet=projet, groupe=groupe).delete()
            
            else:
                # Pour les étudiants individuels (projets individuels)
                etudiant = evaluation['etudiant']
                note_field = f'note_etudiant_{etudiant.id}'
                commentaire_field = f'commentaire_etudiant_{etudiant.id}'
                
                note_value = request.POST.get(note_field)
                commentaire_value = request.POST.get(commentaire_field, '')
                
                if note_value and note_value.strip():
                    try:
                        note_float = float(note_value)
                        
                        # Créer/mettre à jour la soumission
                        soumission, created = Soumission.objects.update_or_create(
                            projet=projet,
                            etudiant=etudiant,
                            defaults={
                                'type_soumission': 'PRESENTATION',
                                'sujet': evaluation.get('sujet'),
                                'note': note_float,
                                'reponse_prof': commentaire_value,
                                'date_evaluation': timezone.now()
                            }
                        )
                        
                        # CORRECTION : Utiliser le titre du projet (même format que pour les groupes)
                        Note.objects.update_or_create(
                            etudiant=etudiant,
                            cours=projet.cours,
                            type_note=f"PROJET_{projet.titre}",  # ← Changé de projet.id à projet.titre
                            defaults={
                                'valeur': note_float, 
                                'max_valeur': 20
                            }
                        )
                        
                        print(f"Note enregistrée pour {etudiant}: {note_float}")
                        
                    except ValueError as e:
                        print(f"Erreur conversion note: {e}")
                        continue
                else:
                    # Si aucune note n'est fournie, supprimer la soumission existante
                    Soumission.objects.filter(projet=projet, etudiant=etudiant).delete()
        
        messages.success(request, "Notes enregistrées avec succès ✅")
        return redirect('noter_projets', projet_id=projet.id)
    
    return render(request, "projet/noter_projets.html", {
        "projet": projet,
        "evaluations": evaluations
    })
    
def filtrer_cours_ajax(request):
    """Filtrer les cours via AJAX selon les sélections"""
    universite_id = request.GET.get('universite')
    annee_id = request.GET.get('annee')
    annexe_id = request.GET.get('annexe')
    
    cours_programmes = ProgrammationCours.objects.select_related(
        "cours", "classe", "classe__filiere", "classe__filiere__annexe"
    )
    
    if universite_id and universite_id != '0':
        cours_programmes = cours_programmes.filter(
            classe__filiere__annexe__universite_id=universite_id
        )
    
    if annee_id and annee_id != '0':
        cours_programmes = cours_programmes.filter(
            classe__annee_id=annee_id
        )
    
    if annexe_id and annexe_id != '0':
        cours_programmes = cours_programmes.filter(
            classe__filiere__annexe_id=annexe_id
        )
    
    data = []
    for cours in cours_programmes:
        data.append({
            'id': cours.id,
            'titre': cours.cours.titre,
            'classe_nom': cours.classe.nom,
            'filiere_nom': cours.classe.filiere.nom,
            'annexe_nom': cours.classe.filiere.annexe.nom,
            'url': reverse('liste_projets', args=[cours.id])
        })
    
    return JsonResponse({'cours': data})
    
def creer_soumission_directe(request, projet_id):
    """Créer une soumission pour les présentations en classe"""
    projet = get_object_or_404(Projet, id=projet_id)
    
    if request.user.role not in ["PROFESSEUR", "ADMIN"]:
        messages.error(request, "Accès réservé aux professeurs")
        return redirect('liste_projets', cours_id=projet.cours.id)
    
    if request.method == "POST":
        type_soumission = request.POST.get('type_soumission')
        note_value = request.POST.get('note')
        commentaires = request.POST.get('commentaires', '')
        
        if projet.type_projet.startswith('GROUPE'):
            groupe_id = request.POST.get('groupe')
            groupe = get_object_or_404(Groupe, id=groupe_id)
            
            sujet = groupe.sujet
            
            soumission = Soumission.objects.create(
                projet=projet,
                groupe=groupe,
                sujet=sujet,
                type_soumission=type_soumission,
                note=float(note_value) if note_value else None,
                commentaires=commentaires,
                date_evaluation=timezone.now()
            )
            
            from core.models.note_model import Note
                
            for etudiant in groupe.etudiants.all():
                Note.objects.update_or_create(
                    etudiant=etudiant,
                    cours=projet.cours,
                    type_note=f"PROJET_{projet.titre}",  # ← CORRIGÉ : utiliser le titre complet
                    defaults={'valeur': float(note_value), 'max_valeur': 20}
                )
                
        else:
            etudiant_id = request.POST.get('etudiant')
            etudiant = get_object_or_404(Etudiant, id=etudiant_id)
            
            sujet = SujetProjet.objects.filter(projet=projet, assigne_a=etudiant).first()
            
            soumission = Soumission.objects.create(
                projet=projet,
                etudiant=etudiant,
                sujet=sujet,
                type_soumission=type_soumission,
                note=float(note_value) if note_value else None,
                commentaires=commentaires,
                date_evaluation=timezone.now()
            )
            
            from core.models.note_model import Note
                
            Note.objects.update_or_create(
                etudiant=etudiant,
                cours=projet.cours,
                type_note=f"PROJET_{projet.titre}",  # ← CORRIGÉ : utiliser le titre complet
                defaults={'valeur': float(note_value), 'max_valeur': 20}
            )
        
        messages.success(request, "✅ Évaluation enregistrée avec succès")
        return redirect('noter_projets', projet_id=projet.id)
    
    if projet.type_projet.startswith('GROUPE'):
        groupes = Groupe.objects.filter(projet=projet).prefetch_related('sujet')
        return render(request, "projet/creer_soumission_directe.html", {
            "projet": projet,
            "groupes": groupes,
            "type": "groupe"
        })
    else:
        etudiants = Etudiant.objects.filter(classe=projet.cours.classe)
        return render(request, "projet/creer_soumission_directe.html", {
            "projet": projet,
            "etudiants": etudiants,
            "type": "individuel"
        })
        
def creer_projet(request, cours_id):
    """Créer un nouveau projet avec gestion des types"""
    cours = get_object_or_404(ProgrammationCours, id=cours_id)
    
    if request.method == "POST":
        titre = request.POST.get('titre')
        description = request.POST.get('description')
        type_projet = request.POST.get('type_projet')
        date_limite = request.POST.get('date_limite')
        max_membres = request.POST.get('max_membres', 1)
        fichier_sujet = request.FILES.get('fichier_sujet')
        
        projet = Projet.objects.create(
            cours=cours,
            titre=titre,
            description=description,
            type_projet=type_projet,
            date_limite=date_limite,
            max_membres=max_membres,
            fichier_sujet_general=fichier_sujet
        )
        
        if projet.peut_avoir_sujets_differents():
            messages.success(request, f"Projet '{titre}' créé. Veuillez maintenant ajouter les sujets individuels.")
            return redirect('ajouter_sujets', projet_id=projet.id)
        else:
            messages.success(request, f"Projet '{titre}' créé avec succès ✅")
            return redirect('liste_projets', cours_id=cours.id)
    
    return render(request, "projet/creer_projet.html", {"cours": cours})

def ajouter_sujets(request, projet_id):
    projet = get_object_or_404(Projet, id=projet_id)
    etudiants = Etudiant.objects.filter(classe=projet.cours.classe)
    
    if not projet.peut_avoir_sujets_differents():
        messages.error(request, "Ce projet ne nécessite pas de sujets différents")
        return redirect('liste_projets', cours_id=projet.cours.id)
    
    if request.method == "POST":
        mode = request.POST.get('mode')
        
        if mode == 'manuel':
            titres = request.POST.getlist('titre[]')
            descriptions = request.POST.getlist('description[]')
            fichiers = request.FILES.getlist('fichier_sujet[]')
            
            for i, (titre, description) in enumerate(zip(titres, descriptions)):
                if titre:
                    sujet = SujetProjet.objects.create(
                        projet=projet,
                        titre=titre,
                        description=description,
                        fichier_sujet=fichiers[i] if i < len(fichiers) else None
                    )
                    # Assignation automatique optionnelle pourrait être ajoutée ici
            
            messages.success(request, "Sujets ajoutés avec succès")
            
        elif mode == 'auto':
            # Créer un sujet par étudiant
            for etudiant in etudiants:
                sujet = SujetProjet.objects.create(
                    projet=projet,
                    titre=f"{projet.titre} - {etudiant.user.get_full_name()}",
                    description=projet.description,
                    fichier_sujet=projet.fichier_sujet_general,
                )
                sujet.assigne_a.add(etudiant)  # Assignation
            
            messages.success(request, f"Sujets attribués automatiquement aux {etudiants.count()} étudiants")
        
        return redirect('gerer_sujets', projet_id=projet.id)
    
    return render(request, "projet/ajouter_sujets.html", {
        "projet": projet,
        "etudiants": etudiants
    })

def gerer_sujets(request, projet_id):
    projet = get_object_or_404(Projet, id=projet_id)
    sujets = SujetProjet.objects.filter(projet=projet).prefetch_related('assigne_a')
    etudiants = Etudiant.objects.filter(classe=projet.cours.classe)
    
    # Étudiants sans sujet
    etudiants_sans_sujet = etudiants.exclude(sujets_assignes__projet=projet)
    
    if request.method == "POST":
        sujet_id = request.POST.get('sujet_id')
        etudiant_ids = request.POST.getlist('etudiants')  # Récupérer plusieurs étudiants
        
        sujet = get_object_or_404(SujetProjet, id=sujet_id)
        
        for etudiant_id in etudiant_ids:
            etudiant = get_object_or_404(Etudiant, id=etudiant_id)
            # Vérifier si l'étudiant n'a pas déjà un sujet pour ce projet
            if SujetProjet.objects.filter(projet=projet, assigne_a=etudiant).exists():
                messages.warning(request, f"{etudiant} a déjà un sujet pour ce projet")
            else:
                sujet.assigne_a.add(etudiant)
                messages.success(request, f"Sujet attribué à {etudiant}")
        
        return redirect('gerer_sujets', projet_id=projet.id)
    
    return render(request, "projet/gerer_sujets.html", {
        "projet": projet,
        "sujets": sujets,
        "etudiants": etudiants,
        "etudiants_sans_sujet": etudiants_sans_sujet
    })

def soumettre_projet(request, projet_id):
    """Soumettre un projet avec gestion des sujets individuels"""
    projet = get_object_or_404(Projet, id=projet_id)
    
    if timezone.now() > projet.date_limite:
        messages.error(request, "❌ La date limite de soumission est dépassée")
        return redirect('liste_projets', cours_id=projet.cours.id)
    
    if request.user.role != "ETUDIANT":
        messages.error(request, "Accès réservé aux étudiants")
        return redirect('liste_projets', cours_id=projet.cours.id)
    
    etudiant = Etudiant.objects.get(user=request.user)
    
    sujet_assigné = None
    groupe = None
    
    # Gestion différente selon le type de projet
    if projet.type_projet.startswith('GROUPE'):
        # Projet de groupe
        groupe = Groupe.objects.filter(projet=projet, etudiants=etudiant).first()
        if not groupe:
            messages.error(request, "Vous n'êtes dans aucun groupe pour ce projet")
            return redirect('liste_projets', cours_id=projet.cours.id)
        
        # Pour les projets de groupe avec sujets différents, vérifier le sujet du groupe
        if projet.type_projet == 'GROUPE_DIFFERENT':
            if not groupe.sujet:
                messages.error(request, "Votre groupe n'a pas de sujet assigné")
                return redirect('liste_projets', cours_id=projet.cours.id)
            sujet_assigné = groupe.sujet
            
    else:
        # Projet individuel
        if projet.peut_avoir_sujets_differents():
            # Projet individuel avec sujets différents
            sujet_assigné = SujetProjet.objects.filter(projet=projet, assigne_a=etudiant).first()
            if not sujet_assigné:
                messages.error(request, "Aucun sujet ne vous a été assigné pour ce projet")
                return redirect('liste_projets', cours_id=projet.cours.id)
        # Pour INDIVIDUEL_COMMUN, pas besoin de sujet individuel
    
    if request.method == "POST":
        if timezone.now() > projet.date_limite:
            messages.error(request, "❌ Trop tard ! La date limite est dépassée")
            return redirect('liste_projets', cours_id=projet.cours.id)
        
        fichier_projet = request.FILES.get('fichier_projet')
        commentaires = request.POST.get('commentaires', '')
        
        if not fichier_projet:
            messages.error(request, "Veuillez sélectionner un fichier")
            return redirect('soumettre_projet', projet_id=projet.id)
        
        if projet.type_projet.startswith('GROUPE'):
            if Soumission.objects.filter(projet=projet, groupe=groupe).exists():
                messages.error(request, "Votre groupe a déjà soumis ce projet")
                return redirect('soumettre_projet', projet_id=projet.id)
        else:
            if Soumission.objects.filter(projet=projet, etudiant=etudiant).exists():
                messages.error(request, "Vous avez déjà soumis ce projet")
                return redirect('soumettre_projet', projet_id=projet.id)
        
        Soumission.objects.create(
            projet=projet,
            groupe=groupe,
            etudiant=etudiant if not projet.type_projet.startswith('GROUPE') else None,
            sujet=sujet_assigné,
            fichier_projet=fichier_projet,
            commentaires=commentaires
        )
        
        messages.success(request, "✅ Projet soumis avec succès")
        return redirect('liste_projets', cours_id=projet.cours.id)
    
    return render(request, "projet/soumettre_projet.html", {
        "projet": projet,
        "groupe": groupe,
        "sujet": sujet_assigné,
        "now": timezone.now()
    })
    
def projet_choose_course(request):
    """Vue pour choisir un cours avec filtrage (similaire à evaluation_choose_course)"""
    user = request.user
    universite_id = request.session.get("universite_id")
    annexe_id = request.session.get('annexe_id')
    universite = None
    annexe = None

    if user.role == "ETUDIANT":
        classe = user.etudiant.classe
        cours_programmes = classe.programmationcours_set.select_related(
            'classe', 'classe__filiere', 'classe__filiere__annexe', 'classe__filiere__annexe__universite'
        ).all()
    else:
        if universite_id:
            universite = get_object_or_404(Universite, id=universite_id)
            cours_programmes = ProgrammationCours.objects.select_related(
                'classe', 'classe__filiere', 'classe__filiere__annexe', 'classe__filiere__annexe__universite'
            ).filter(
                classe__filiere__annexe__universite_id=universite_id
            )
            
            if annexe_id:
                annexe = get_object_or_404(Annexe, id=annexe_id)
                cours_programmes = cours_programmes.filter(
                    classe__filiere__annexe_id=annexe_id
                )
        else:
            cours_programmes = ProgrammationCours.objects.select_related(
                'classe', 'classe__filiere', 'classe__filiere__annexe', 'classe__filiere__annexe__universite'
            ).all()

    return render(request, 'projet/choose_course.html', {
        'cours_programmes': cours_programmes,
        'universite': universite,
        'annexe': annexe
    })

def projet_by_class(request):
    """Liste des classes avec bouton pour voir les projets (similaire à evaluation_by_class)"""
    universite_id = request.session.get('universite_id')
    annee_id = request.session.get('annee_academique_id')
    annexe_id = request.session.get('annexe_id')
    
    # Charger seulement les classes actives
    classes = Classe.objects.filter(active=True).select_related(
        'filiere__annexe__universite', 'annee'
    )

    # Filtrage par université
    if request.user.role == "PROFESSEUR" and universite_id:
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

    return render(request, 'projet/projet_by_class.html', {
        'classes': classes,
        'filieres': unique_filieres,
        'annexes': unique_annexes,
        'annees': unique_annees,
    })

def projet_class_detail(request, class_id):
    """Affiche les cours programmés pour une classe spécifique avec leurs projets"""
    classe = get_object_or_404(Classe, id=class_id)
    programmations = ProgrammationCours.objects.filter(
        classe=classe, 
        active=True
    ).select_related('cours')
    
    # Ajouter le nombre de projets pour chaque cours
    for programmation in programmations:
        programmation.projet_count = Projet.objects.filter(
            cours=programmation
        ).count()
    
    return render(request, 'projet/projet_class_detail.html', {
        'classe': classe,
        'programmations': programmations
    })
    
def detail_soumission(request, soumission_id):
    """Afficher le détail d'une soumission"""
    soumission = get_object_or_404(Soumission, id=soumission_id)
    return render(request, "projet/detail_soumission.html", {
        "soumission": soumission
    })


def assigner_sujet_groupe(request, projet_id):
    """Assigner un sujet à un groupe"""
    projet = get_object_or_404(Projet, id=projet_id)
    groupes = Groupe.objects.filter(projet=projet).prefetch_related('etudiants')
    sujets = SujetProjet.objects.filter(projet=projet)
    
    if request.method == "POST":
        groupe_id = request.POST.get('groupe_id')
        sujet_id = request.POST.get('sujet_id')
        
        groupe = get_object_or_404(Groupe, id=groupe_id)
        sujet = get_object_or_404(SujetProjet, id=sujet_id) if sujet_id else None
        
        # Vérifier si le sujet n'est pas déjà assigné à un autre groupe
        if sujet and sujet.groupes_assignes.exists():
            messages.warning(request, f"Ce sujet est déjà assigné à un autre groupe")
        else:
            groupe.sujet = sujet
            groupe.save()
            messages.success(request, f"Sujet assigné au groupe {groupe.nom}")
        
        return redirect('assigner_sujet_groupe', projet_id=projet.id)
    
    return render(request, "projet/assigner_sujet_groupe.html", {
        "projet": projet,
        "groupes": groupes,
        "sujets": sujets
    })