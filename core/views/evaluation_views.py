# evaluation_views.py
from datetime import datetime, time
from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from core.models import Evaluation, Question, Choix, ReponseEtudiant
from core.models import ProgrammationCours
from django.utils import timezone
from core.models.annee_model import AnneeAcademique
from core.models.classe_model import Classe
from core.models.note_model import Note
from core.models.universite_model import Universite
from core.models.annexe_model import Annexe
from django.contrib import messages
from django.views.decorators.csrf import csrf_exempt



def evaluation_list(request, cours_id=None):
    user = request.user
    universite_id = request.session.get("universite_id")
    cours = get_object_or_404(ProgrammationCours, id=cours_id)
    annee_id = request.session.get('annee_academique_id')
    annexe_id = request.session.get('annexe_id')
    universite = None
    annee = None
    annexe = None

    # Récupération de base
    evaluations = Evaluation.objects.select_related(
        "cours__classe__filiere__annexe__universite",
        "cours__classe__annee"
    )

    if cours_id:
        cours = get_object_or_404(ProgrammationCours, id=cours_id)
        evaluations = evaluations.filter(cours=cours)
    else:
        cours = None

    # Cas professeur
    if user.role == "PROFESSEUR":
        # Filtrage par université (niveau 1)
        if universite_id:
            universite = get_object_or_404(Universite, id=universite_id)
            evaluations = evaluations.filter(
                cours__classe__filiere__annexe__universite_id=universite_id
            )
        
        # Filtrage par année académique (niveau 2)
        if annee_id and annee_id != '0':
            try:
                annee = get_object_or_404(AnneeAcademique, id=annee_id)
                evaluations = evaluations.filter(cours__classe__annee_id=annee_id)
            except:
                pass
        
        # Filtrage par annexe (niveau 3)
        if annexe_id and annexe_id != '0':
            try:
                annexe = get_object_or_404(Annexe, id=annexe_id)
                evaluations = evaluations.filter(
                    cours__classe__filiere__annexe_id=annexe_id
                )
            except:
                pass

    # Cas étudiant → seulement ses cours
    elif user.role == "ETUDIANT":
        if hasattr(user, 'etudiant') and user.etudiant.classe:
            classe = user.etudiant.classe
            evaluations = evaluations.filter(cours__classe_id=classe.id)
        else:
            evaluations = Evaluation.objects.none()

    return render(request, "evaluation/evaluation_list.html", {
        "cours": cours,
        "evaluations": evaluations,
        "universite": universite,
        "annee": annee,
        "annexe": annexe
    })

def evaluation_create(request, cours_id):
    cours = get_object_or_404(ProgrammationCours, id=cours_id)
    if request.method == "POST":
        titre = request.POST.get('titre')
        type_evaluation = request.POST.get('type_evaluation')
        duree = request.POST.get('duree', 30)
        note_maximale = request.POST.get('note_maximale', 20.0)
        
        Evaluation.objects.create(
            titre=titre,
            type_evaluation=type_evaluation,
            cours=cours,
            duree_minutes=duree,
            note_maximale=note_maximale,
            is_active=False
        )
        return redirect('evaluation_list', cours_id=cours.id)
    
    return render(request, 'evaluation/evaluation_form.html', {'cours': cours})

def evaluation_toggle_active(request, evaluation_id):
    evaluation = get_object_or_404(Evaluation, id=evaluation_id)
    if request.method == 'POST' and request.user.role != "ETUDIANT":
        evaluation.is_active = not evaluation.is_active
        if evaluation.is_active:
            evaluation.date_creation = timezone.now()
        evaluation.save()
        if request.headers.get('x-requested-with') == 'XMLHttpRequest':
            return JsonResponse({'is_active': evaluation.is_active})
    return redirect('evaluation_list', cours_id=evaluation.cours.id)

def evaluation_detail(request, evaluation_id):
    evaluation = get_object_or_404(Evaluation, id=evaluation_id)
    questions = evaluation.questions.prefetch_related("choix").all()
    etudiant = getattr(request.user, 'etudiant', None)

    for q in questions:
        q.multiple = q.choix.filter(correct=True).count() > 1

    reponses_existantes = ReponseEtudiant.objects.filter(
        etudiant=etudiant, question__evaluation=evaluation
    ) if etudiant else None

    score = None
    score_sur_20 = None
    max_score = questions.count()
    corrections = []
    time_spent = 0
    tab_changes = 0

    if request.user.role == "ETUDIANT" and not evaluation.is_active:
        message_inactive = "Cette évaluation n'est pas encore activée. Vous ne pouvez pas la passer."
        return render(request, 'evaluation/evaluation_detail.html', {
            'evaluation': evaluation,
            'message_inactive': message_inactive,
            'questions': questions
        })

    if request.method == "POST" and (not reponses_existantes or not reponses_existantes.exists()):
        time_spent = int(request.POST.get("time_spent", 0))
        tab_changes = int(request.POST.get("tab_changes", 0))
        
        # Vérifier si le temps passé est suspect (trop court ou trop long)
        is_cheating_suspected = False
        if time_spent < (evaluation.duree_minutes * 60 * 0.2):  # Moins de 20% du temps alloué
            is_cheating_suspected = True
        if tab_changes > 3:  # Plus de 3 changements d'onglet
            is_cheating_suspected = True
            
        for question in questions:
            if question.type_question == "TEXTE":
                texte = request.POST.get(f"question_{question.id}")
                ReponseEtudiant.objects.create(
                    etudiant=etudiant, 
                    question=question, 
                    texte=texte,
                    time_spent_seconds=time_spent,
                    tab_changes=tab_changes,
                    is_cheating_suspected=is_cheating_suspected
                )
            else:
                choix_ids = request.POST.getlist(f"question_{question.id}")
                for choix_id in choix_ids:
                    choix = Choix.objects.filter(id=choix_id).first()
                    if choix:
                        ReponseEtudiant.objects.create(
                            etudiant=etudiant, 
                            question=question, 
                            choix=choix,
                            time_spent_seconds=time_spent,
                            tab_changes=tab_changes,
                            is_cheating_suspected=is_cheating_suspected
                        )
        return redirect('evaluation_detail', evaluation_id=evaluation.id)

    # Récupérer le temps passé et les changements d'onglet si l'étudiant a déjà répondu
    if reponses_existantes and reponses_existantes.exists():
        first_response = reponses_existantes.first()
        time_spent = first_response.time_spent_seconds
        tab_changes = first_response.tab_changes
        
        correct_count = 0
        for question in questions:
            reponses = reponses_existantes.filter(question=question)
            bonnes_choix = question.choix.filter(correct=True)
            reponses_etudiant = [reponse.choix for reponse in reponses if reponse.choix]

            if question.type_question == "TEXTE":
                etudiant_texte = reponses.first().texte if reponses.exists() else ""
                corrections.append({
                    'question': question,
                    'type': 'TEXTE',
                    'etudiant_texte': etudiant_texte,
                    'bonnes_choix': []
                })
            else:
                bonnes_reponses_selectionnees = all(choix in reponses_etudiant for choix in bonnes_choix)
                mauvaises_reponses_selectionnees = any(choix not in bonnes_choix for choix in reponses_etudiant)
                
                est_correct = bonnes_reponses_selectionnees and not mauvaises_reponses_selectionnees
                if est_correct:
                    correct_count += 1
                
                corrections.append({
                    'question': question,
                    'type': 'QCM',
                    'etudiant_choix': reponses_etudiant,
                    'bonnes_choix': bonnes_choix,
                    'est_correct': est_correct
                })
        
        score = correct_count
        score_sur_20 = (correct_count / max_score) * evaluation.note_maximale if max_score > 0 else 0

        if etudiant:
            Note.objects.update_or_create(
                etudiant=etudiant,
                cours=evaluation.cours,
                type_note=f"EVALUATION_{evaluation.titre[:20]}",
                defaults={
                    'valeur': score_sur_20,
                    'max_valeur': evaluation.note_maximale
                }
            )

    return render(request, 'evaluation/evaluation_detail.html', {
        'evaluation': evaluation,
        'questions': questions,
        'reponses_existantes': reponses_existantes,
        'score': score,
        'max_score': max_score,
        'score_sur_20': score_sur_20,
        'note_maximale': evaluation.note_maximale,
        'corrections': corrections,
        'time_spent': time_spent,
        'tab_changes': tab_changes
    })

def question_list(request, evaluation_id):
    evaluation = get_object_or_404(Evaluation, id=evaluation_id)
    questions = evaluation.questions.all()
    return render(request, 'evaluation/question_list.html', {'evaluation': evaluation, 'questions': questions})

def question_create(request, evaluation_id):
    evaluation = get_object_or_404(Evaluation, id=evaluation_id)
    
    if request.method == "POST":
        question_texts = request.POST.getlist('question_text[]')
        question_types = request.POST.getlist('question_type[]')
        
        for i, (texte, type_question) in enumerate(zip(question_texts, question_types)):
            if texte.strip():
                question = Question.objects.create(
                    evaluation=evaluation, 
                    texte=texte, 
                    type_question=type_question
                )
                
                # Chercher tous les choix pour cette question
                j = 0
                while True:
                    choice_key = f'choice_{i}_{j}'
                    if choice_key not in request.POST:
                        break
                    
                    choice_text = request.POST.get(choice_key, '').strip()
                    if choice_text:
                        correct_key = f'correct_{i}_{j}'
                        is_correct = correct_key in request.POST
                        
                        Choix.objects.create(
                            question=question,
                            texte=choice_text,
                            correct=is_correct
                        )
                    
                    j += 1
        
        return redirect('question_list', evaluation_id=evaluation.id)
    
    return render(request, 'evaluation/question_form.html', {'evaluation': evaluation})

def evaluation_results(request, evaluation_id):
    evaluation = get_object_or_404(Evaluation, id=evaluation_id)
    questions = evaluation.questions.all()
    etudiants_scores = []

    etudiants = set(reponse.etudiant for reponse in ReponseEtudiant.objects.filter(question__evaluation=evaluation))
    for etudiant in etudiants:
        reponses = ReponseEtudiant.objects.filter(etudiant=etudiant, question__evaluation=evaluation)
        score = sum(1 for r in reponses if r.choix and r.choix.correct)
        etudiants_scores.append({'etudiant': etudiant, 'score': score, 'reponses': reponses})

    return render(request, 'evaluation/evaluation_results.html', {
        'evaluation': evaluation,
        'questions': questions,
        'etudiants_scores': etudiants_scores
    })

def evaluation_choose_course(request):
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

    return render(request, 'evaluation/choose_course.html', {
        'cours_programmes': cours_programmes,
        'universite': universite,
        'annexe': annexe
    })

def evaluation_by_class(request):
    """
    Nouvelle vue pour afficher la liste des classes avec un bouton "Voir les évaluations"
    """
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

    return render(request, 'evaluation/evaluation_by_class.html', {
        'classes': classes,
        'filieres': unique_filieres,
        'annexes': unique_annexes,
        'annees': unique_annees,
    })

def evaluation_class_detail(request, class_id):
    """
    Affiche les cours programmés pour une classe spécifique avec leurs évaluations
    """
    classe = get_object_or_404(Classe, id=class_id)
    programmations = ProgrammationCours.objects.filter(
        classe=classe, 
        active=True
    ).select_related('cours')
    
    # Ajouter le nombre d'évaluations pour chaque cours
    for programmation in programmations:
        programmation.evaluation_count = Evaluation.objects.filter(
            cours=programmation, 
            is_active=True
        ).count()
    
    return render(request, 'evaluation/evaluation_class_detail.html', {
        'classe': classe,
        'programmations': programmations
    })
    
    
def question_edit(request, evaluation_id, question_id):
    evaluation = get_object_or_404(Evaluation, id=evaluation_id)
    question = get_object_or_404(Question, id=question_id, evaluation=evaluation)
    
    if request.method == "POST":
        question.texte = request.POST.get('texte')
        question.type_question = request.POST.get('type_question')
        question.save()
        
        # Supprimer les anciens choix
        question.choix.all().delete()
        
        # Ajouter les nouveaux choix pour les questions QCM
        if question.type_question != "TEXTE":
            i = 0
            while True:
                choice_key = f'choice_{i}'
                if choice_key not in request.POST:
                    break
                
                choice_text = request.POST.get(choice_key, '').strip()
                if choice_text:
                    correct_key = f'correct_{i}'
                    is_correct = correct_key in request.POST
                    
                    Choix.objects.create(
                        question=question,
                        texte=choice_text,
                        correct=is_correct
                    )
                
                i += 1
        
        messages.success(request, "Question modifiée avec succès.")
        return redirect('question_list', evaluation_id=evaluation.id)
    
    # Préparer les données pour le formulaire d'édition
    choices = question.choix.all() if question.type_question != "TEXTE" else []
    
    return render(request, 'evaluation/question_edit.html', {
        'evaluation': evaluation,
        'question': question,
        'choices': choices
    })

def question_delete(request, evaluation_id, question_id):
    evaluation = get_object_or_404(Evaluation, id=evaluation_id)
    question = get_object_or_404(Question, id=question_id, evaluation=evaluation)
    
    question.delete()
    messages.success(request, "Question supprimée avec succès.")
    
    return redirect('question_list', evaluation_id=evaluation.id)