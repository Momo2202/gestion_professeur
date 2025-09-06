# note_views.py
import csv
from django.http import HttpResponse
from django.shortcuts import render, redirect, get_object_or_404
from core.models import Note, ProgrammationCours, Etudiant
from django.contrib import messages
from django.db import transaction

from core.models.classe_model import Classe
from core.models.projet_model import Projet

def note_choose_course(request):
    universite_id = request.session.get('universite_id')
    annee_id = request.session.get('annee_academique_id')
    annexe_id = request.session.get('annexe_id')
    
    cours_programmes = ProgrammationCours.objects.select_related("cours", "classe")
    
    if universite_id:
        cours_programmes = cours_programmes.filter(classe__filiere__annexe__universite_id=universite_id)
    
    if annee_id:
        cours_programmes = cours_programmes.filter(classe__annee_id=annee_id)
    
    if annexe_id:
        cours_programmes = cours_programmes.filter(classe__filiere__annexe_id=annexe_id)
    
    return render(request, "notes/choose_course.html", {
        "cours_programmes": cours_programmes,
        "universite_id": universite_id,
        "annee_id": annee_id,
        "annexe_id": annexe_id
    })

def get_appreciation(moyenne):
    if moyenne is None:
        return "-"
    if moyenne < 10:
        return "Insuffisant"
    elif 10 <= moyenne < 12:
        return "Passable"
    elif 12 <= moyenne < 14:
        return "Assez-Bien"
    elif 14 <= moyenne < 16:
        return "Bien"
    elif 16 <= moyenne < 18:
        return "Très-Bien"
    else:
        return "Excellent"

def note_classe(request, cours_id):
    """Liste des notes pour un cours spécifique"""
    cours = get_object_or_404(ProgrammationCours, id=cours_id)
    etudiants = Etudiant.objects.filter(classe=cours.classe)
    notes_existantes = Note.objects.filter(cours=cours)
    
    types_notes = list(notes_existantes.values_list('type_note', flat=True).distinct())
    
    notes_calculees = ["NOTE_CLASSE", "NOTE_EXAMEN", "MOYENNE_GENERALE", "STATUT"]
    excluded_list = ["NOTE_CLASSE", "NOTE_EXAMEN", "MOYENNE_GENERALE", "STATUT"]
    types_a_afficher = [t for t in types_notes if t not in excluded_list or t.startswith('PROJET_')]
    
    # Récupérer les informations des projets pour afficher les titres
    projets_notes = {}
    for type_note in types_notes:
        if type_note.startswith('PROJET_'):
            try:
                # Extraire le titre du projet (tout ce qui suit "PROJET_")
                projet_titre = type_note.replace('PROJET_', '')
                projets_notes[type_note] = projet_titre
            except:
                projets_notes[type_note] = type_note
    
    # Filtrer pour n'afficher que les notes non calculées dans les colonnes supplémentaires
    types_a_afficher = [t for t in types_notes if t not in excluded_list]
    
    # Ajouter les notes calculées à la fin pour l'ordre d'affichage
    for note_type in notes_calculees:
        if Note.objects.filter(cours=cours, type_note=note_type).exists():
            types_a_afficher.append(note_type)
    
    etudiants_data = []
    etudiants_moyennes = []
    
    for etudiant in etudiants:
        notes_dict = {}
        moyenne_etudiant = None
        
        for type_note in types_a_afficher:
            note = notes_existantes.filter(etudiant=etudiant, type_note=type_note).first()
            if type_note == "STATUT" and note:
                notes_dict[type_note] = "VALIDÉ" if note.valeur == 1 else "AJOURNÉ"
            elif type_note == "MOYENNE_GENERALE" and note:
                notes_dict[type_note] = note.valeur
                moyenne_etudiant = note.valeur
            else:
                notes_dict[type_note] = note.valeur if note else ''
        
        # Ajouter l'appréciation
        appreciation = get_appreciation(moyenne_etudiant)
        notes_dict["APPRECIATION"] = appreciation
        
        etudiants_data.append({
            'etudiant': etudiant,
            'notes': notes_dict,
            'moyenne': moyenne_etudiant
        })
        
        if moyenne_etudiant is not None:
            etudiants_moyennes.append({
                'etudiant': etudiant,
                'moyenne': moyenne_etudiant
            })
    
    # Calculer les 3 meilleurs et 3 moins bons étudiants
    meilleurs_etudiants = []
    moins_bons_etudiants = []
    
    if etudiants_moyennes:
        # Trier par moyenne décroissante
        etudiants_tries = sorted(etudiants_moyennes, key=lambda x: x['moyenne'], reverse=True)
        
        # 3 meilleurs
        meilleurs_etudiants = etudiants_tries[:3]
        
        # 3 moins bons (en inversant l'ordre)
        moins_bons_etudiants = sorted(etudiants_moyennes, key=lambda x: x['moyenne'])[:3]
        # Inverser pour avoir du plus mauvais au moins mauvais
        moins_bons_etudiants.reverse()
    
    return render(request, "notes/note_classe.html", {
        "cours": cours,
        "types_notes": types_a_afficher,
        "etudiants_data": etudiants_data,
        "notes_calculees": notes_calculees,
        "meilleurs_etudiants": meilleurs_etudiants,
        "moins_bons_etudiants": moins_bons_etudiants,
        "projets_notes": projets_notes,
        "excluded_list": excluded_list
    })
def export_notes_csv(request, cours_id):
    cours = get_object_or_404(ProgrammationCours, id=cours_id)
    notes = Note.objects.filter(cours=cours)

    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = f'attachment; filename="notes_{cours.id}.csv"'

    writer = csv.writer(response)
    writer.writerow(["Etudiant", "Cours", "Type", "Valeur", "Max"])
    for note in notes:
        writer.writerow([note.etudiant, note.cours, note.type_note, note.valeur, note.max_valeur])

    return response

def import_notes_csv(request, cours_id):
    cours = get_object_or_404(ProgrammationCours, id=cours_id)
    if request.method == "POST" and request.FILES.get("file"):
        file = request.FILES["file"].read().decode("utf-8").splitlines()
        reader = csv.DictReader(file)
        for row in reader:
            etudiant = Etudiant.objects.get(id=row["EtudiantID"])
            Note.objects.update_or_create(
                etudiant=etudiant,
                cours=cours,
                type_note=row.get("Type", "SEQUENCE"),
                defaults={"valeur": float(row["Valeur"]), "max_valeur": float(row.get("Max", 20))}
            )
        messages.success(request, "Import terminé ✅")
        return redirect("note_classe", cours_id=cours.id)
    return render(request, "notes/import_notes.html", {"cours": cours})

def liste_notes(request):
    cours_programmes = ProgrammationCours.objects.filter(notes__isnull=False).distinct()
    return render(request, "notes/liste_notes.html", {
        "cours_programmes": cours_programmes
    })

def ajouter_notes_cours(request, cours_id):
    cours = get_object_or_404(ProgrammationCours, id=cours_id)
    etudiants = Etudiant.objects.filter(classe=cours.classe).order_by('nom', 'prenom')
    
    if request.method == "POST":
        type_note = request.POST.get('type_note', '').strip()
        
        if not type_note:
            messages.error(request, "Veuillez saisir un type de note")
            return redirect('ajouter_notes_cours', cours_id=cours.id)
        
        with transaction.atomic():
            for etudiant in etudiants:
                field_name = f"note_{etudiant.id}"
                val = request.POST.get(field_name, '').strip()
                
                if val:
                    try:
                        valeur = float(val.replace(',', '.'))
                        Note.objects.update_or_create(
                            etudiant=etudiant,
                            cours=cours,
                            type_note=type_note,
                            defaults={'valeur': valeur, 'max_valeur': 20}
                        )
                    except ValueError:
                        pass
                else:
                    Note.objects.filter(
                        etudiant=etudiant,
                        cours=cours,
                        type_note=type_note
                    ).delete()
        
        messages.success(request, f"Notes de type '{type_note}' enregistrées avec succès ✅")
        return redirect('note_classe', cours_id=cours.id)

    return render(request, "notes/ajouter_notes.html", {
        'cours': cours,
        'etudiants': etudiants,
    })

def modifier_notes_cours(request, cours_id):
    cours = get_object_or_404(ProgrammationCours, id=cours_id)
    etudiants = Etudiant.objects.filter(classe=cours.classe).order_by('nom', 'prenom')

    # Récupérer tous les types de notes existants pour ce cours
    types_notes = list(Note.objects.filter(cours=cours)
                      .values_list('type_note', flat=True)
                      .distinct())
    
    if not types_notes:
        types_notes = ['SEQUENCE', 'EVALUATION', 'TP1']

    # Préparer les données pour le template
    etudiants_data = []
    for etudiant in etudiants:
        notes_dict = {}
        for type_note in types_notes:
            try:
                note = Note.objects.get(cours=cours, etudiant=etudiant, type_note=type_note)
                notes_dict[type_note] = note.valeur
            except Note.DoesNotExist:
                notes_dict[type_note] = ''
        
        etudiants_data.append({
            'etudiant': etudiant,
            'notes': notes_dict
        })

    if request.method == "POST":
        with transaction.atomic():
            for etudiant in etudiants:
                for type_note in types_notes:
                    field_name = f"note_{etudiant.id}_{type_note}"
                    val = request.POST.get(field_name, '').strip()
                    
                    if val:
                        try:
                            valeur = float(val.replace(',', '.'))
                            Note.objects.update_or_create(
                                etudiant=etudiant,
                                cours=cours,
                                type_note=type_note,
                                defaults={'valeur': valeur, 'max_valeur': 20}
                            )
                        except ValueError:
                            pass
                    else:
                        # Supprimer la note si le champ est vide
                        Note.objects.filter(
                            etudiant=etudiant,
                            cours=cours,
                            type_note=type_note
                        ).delete()
        
        messages.success(request, "Notes mises à jour ✅")
        return redirect("note_classe", cours_id=cours.id)

    return render(request, "notes/modifier_notes_cours.html", {
        'cours': cours,
        'types_notes': types_notes,
        'etudiants_data': etudiants_data,
    })

def mes_notes(request):
    if not request.user.is_authenticated or request.user.role != "ETUDIANT":
        messages.error(request, "Accès réservé aux étudiants")
        return redirect('login')
    
    try:
        etudiant = Etudiant.objects.get(user=request.user)
    except Etudiant.DoesNotExist:
        messages.error(request, "Profil étudiant non trouvé")
        return redirect('login')
    
    notes = Note.objects.filter(etudiant=etudiant).select_related('cours__cours')
    
    notes_par_cours = {}
    for note in notes:
        cours_id = note.cours.id
        if cours_id not in notes_par_cours:
            notes_par_cours[cours_id] = {
                'cours': note.cours,
                'notes': {}
            }
        notes_par_cours[cours_id]['notes'][note.type_note] = note.valeur
    
    return render(request, "notes/mes_notes.html", {
        'etudiant': etudiant,
        'notes_par_cours': notes_par_cours.values(),
        'notes': notes,
    })

def calculer_moyenne_generale(request, cours_id):
    cours = get_object_or_404(ProgrammationCours, id=cours_id)
    etudiants = Etudiant.objects.filter(classe=cours.classe)
    
    # Coefficients par défaut (vous pouvez les rendre configurables)
    coeff_classe = 0.6
    coeff_examen = 0.4
    seuil_validation = 10.0  # Seuil de validation
    
    with transaction.atomic():
        for etudiant in etudiants:
            # Récupérer la note de classe
            note_classe_obj = Note.objects.filter(
                etudiant=etudiant,
                cours=cours,
                type_note="NOTE_CLASSE"
            ).first()
            
            # Récupérer la note d'examen
            note_examen_obj = Note.objects.filter(
                etudiant=etudiant,
                cours=cours,
                type_note="NOTE_EXAMEN"
            ).first()
            
            note_classe = note_classe_obj.valeur if note_classe_obj else 0
            note_examen = note_examen_obj.valeur if note_examen_obj else 0
            
            # Calculer la moyenne générale seulement si les deux notes existent
            if note_classe > 0 and note_examen > 0:
                moyenne = (note_classe * coeff_classe) + (note_examen * coeff_examen)
                
                # Déterminer le statut (on utilise 1 pour VALIDÉ, 0 pour AJOURNÉ)
                statut_value = 1 if moyenne >= seuil_validation else 0
                
                # Mettre à jour ou créer la moyenne générale
                Note.objects.update_or_create(
                    etudiant=etudiant,
                    cours=cours,
                    type_note="MOYENNE_GENERALE",
                    defaults={
                        'valeur': round(moyenne, 2),
                        'max_valeur': 20
                    }
                )
                
                # Mettre à jour ou créer le statut (on utilise des valeurs numériques)
                Note.objects.update_or_create(
                    etudiant=etudiant,
                    cours=cours,
                    type_note="STATUT",
                    defaults={
                        'valeur': statut_value,
                        'max_valeur': 1  # 1 représente la valeur maximale pour le statut
                    }
                )
    
    messages.success(request, "Moyennes générales et statuts calculés ✅")
    return redirect('note_classe', cours_id=cours.id)


def selectionner_notes_calcul(request, cours_id):
    cours = get_object_or_404(ProgrammationCours, id=cours_id)
    types_notes = Note.objects.filter(cours=cours).values_list('type_note', flat=True).distinct()
    
    if request.method == "POST":
        notes_classe = request.POST.getlist('notes_classe')
        request.session[f'notes_classe_{cours_id}'] = notes_classe
        
        notes_examen = request.POST.getlist('notes_examen')
        request.session[f'notes_examen_{cours_id}'] = notes_examen
        
        messages.success(request, "Sélection enregistrée ✅")
        return redirect('note_classe', cours_id=cours_id)
    
    return render(request, "notes/selectionner_notes.html", {
        'cours': cours,
        'types_notes': types_notes,
    })

def calculer_notes_classe(request, cours_id):
    cours = get_object_or_404(ProgrammationCours, id=cours_id)
    etudiants = Etudiant.objects.filter(classe=cours.classe)
    
    notes_selectionnees = request.session.get(f'notes_classe_{cours_id}', [])
    
    with transaction.atomic():
        for etudiant in etudiants:
            notes = Note.objects.filter(
                etudiant=etudiant,
                cours=cours,
                type_note__in=notes_selectionnees
            )
            
            if notes.exists():
                moyenne = sum(note.valeur for note in notes) / notes.count()
                Note.objects.update_or_create(
                    etudiant=etudiant,
                    cours=cours,
                    type_note="NOTE_CLASSE",
                    defaults={'valeur': moyenne, 'max_valeur': 20}
                )
    
    messages.success(request, "Notes de classe calculées ✅")
    return redirect('note_classe', cours_id=cours.id)

def calculer_note_examen(request, cours_id):
    cours = get_object_or_404(ProgrammationCours, id=cours_id)
    etudiants = Etudiant.objects.filter(classe=cours.classe)
    
    notes_selectionnees = request.session.get(f'notes_examen_{cours_id}', [])
    
    if not notes_selectionnees:
        messages.error(request, "Aucune note d'examen sélectionnée")
        return redirect('note_classe', cours_id=cours_id)
    
    with transaction.atomic():
        for etudiant in etudiants:
            notes = Note.objects.filter(
                etudiant=etudiant,
                cours=cours,
                type_note__in=notes_selectionnees
            )
            
            if notes.exists():
                moyenne = sum(note.valeur for note in notes) / notes.count()
                Note.objects.update_or_create(
                    etudiant=etudiant,
                    cours=cours,
                    type_note="NOTE_EXAMEN",
                    defaults={'valeur': moyenne, 'max_valeur': 20}
                )
    
    messages.success(request, "Notes d'examen calculées ✅")
    return redirect('note_classe', cours_id=cours.id)

def note_by_class(request):
    """
    View to show classes for note management (consistent with evaluations)
    """
    universite_id = request.session.get('universite_id')
    annee_id = request.session.get('annee_academique_id')
    annexe_id = request.session.get('annexe_id')
    
    # Load only active classes
    classes = Classe.objects.filter(active=True).select_related(
        'filiere__annexe__universite', 'annee'
    )

    # Filtering by university
    if request.user.role == "PROFESSEUR" and universite_id:
        classes = classes.filter(filiere__annexe__universite_id=universite_id)
    
    # Filtering by academic year
    if annee_id:
        classes = classes.filter(annee_id=annee_id)
    
    # Filtering by annex
    if annexe_id:
        classes = classes.filter(filiere__annexe_id=annexe_id)

    # GET filters
    filiere_id = request.GET.get('filiere')
    annexe_filter_id = request.GET.get('annexe')
    annee_filter_id = request.GET.get('annee')

    if filiere_id and filiere_id != "0":
        classes = classes.filter(filiere_id=int(filiere_id))
    if annexe_filter_id and annexe_filter_id != "0":
        classes = classes.filter(filiere__annexe_id=int(annexe_filter_id))
    if annee_filter_id and annee_filter_id != "0":
        classes = classes.filter(annee_id=int(annee_filter_id))

    # Prepare data for filters (similar to evaluation_by_class)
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

    return render(request, 'notes/note_by_class.html', {
        'classes': classes,
        'filieres': unique_filieres,
        'annexes': unique_annexes,
        'annees': unique_annees,
    })

def note_class_detail(request, class_id):
    """
    Shows scheduled courses for a specific class with note management options
    """
    classe = get_object_or_404(Classe, id=class_id)
    programmations = ProgrammationCours.objects.filter(
        classe=classe, 
        active=True
    ).select_related('cours')
    
    # Add note statistics for each course
    for programmation in programmations:
        programmation.note_count = Note.objects.filter(
            cours=programmation
        ).count()
        programmation.student_count = Etudiant.objects.filter(
            classe=classe
        ).count()
    
    return render(request, 'notes/note_class_detail.html', {
        'classe': classe,
        'programmations': programmations
    })