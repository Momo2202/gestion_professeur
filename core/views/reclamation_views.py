# reclamation_views.py
from django.utils import timezone
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from core.models import Reclamation, Note, Etudiant, ProgrammationCours

def faire_reclamation(request, note_id):
    """Vue pour permettre à un étudiant de faire une réclamation"""
    if not request.user.is_authenticated or request.user.role != "ETUDIANT":
        messages.error(request, "Accès réservé aux étudiants")
        return redirect('login')
    
    try:
        etudiant = Etudiant.objects.get(user=request.user)
        note = Note.objects.get(id=note_id, etudiant=etudiant)
    except (Etudiant.DoesNotExist, Note.DoesNotExist):
        messages.error(request, "Note non trouvée")
        return redirect('mes_notes')
    
    reclamation_existante = Reclamation.objects.filter(note=note, etudiant=etudiant).first()
    
    if request.method == "POST":
        message = request.POST.get('message', '').strip()
        
        if not message:
            messages.error(request, "Veuillez saisir un message pour votre réclamation")
            return redirect('faire_reclamation', note_id=note.id)
        
        if reclamation_existante:
            messages.error(request, "Vous avez déjà fait une réclamation pour cette note")
            return redirect('mes_notes')
        
        Reclamation.objects.create(
            etudiant=etudiant,
            note=note,
            message=message
        )
        
        messages.success(request, "✅ Votre réclamation a été envoyée avec succès")
        return redirect('mes_notes')
    
    return render(request, "notes/faire_reclamation.html", {
        'note': note,
        'reclamation_existante': reclamation_existante,
    })

def mes_reclamations(request):
    """Vue pour que l'étudiant voie ses réclamations"""
    if not request.user.is_authenticated or request.user.role != "ETUDIANT":
        messages.error(request, "Accès réservé aux étudiants")
        return redirect('login')
    
    try:
        etudiant = Etudiant.objects.get(user=request.user)
        reclamations = Reclamation.objects.filter(etudiant=etudiant).select_related('note', 'note__cours')
    except Etudiant.DoesNotExist:
        messages.error(request, "Profil étudiant non trouvé")
        return redirect('login')
    
    return render(request, "notes/mes_reclamations.html", {
        'reclamations': reclamations,
    })

def gerer_reclamations(request, cours_id=None):
    """Vue pour que les professeurs gèrent les réclamations"""
    if request.user.role not in ["PROFESSEUR", "ADMIN"]:
        messages.error(request, "Accès réservé aux professeurs et administrateurs")
        return redirect('login')
    
    if cours_id:
        cours = get_object_or_404(ProgrammationCours, id=cours_id)
        reclamations = Reclamation.objects.filter(note__cours=cours).select_related('etudiant', 'note')
    else:
        reclamations = Reclamation.objects.all().select_related('etudiant', 'note')
    
    statut = request.GET.get('statut')
    if statut:
        reclamations = reclamations.filter(statut=statut)
    
    stats = {
        'total': reclamations.count(),
        'en_attente': reclamations.filter(statut='EN_ATTENTE').count(),
        'traitees': reclamations.filter(statut='TRAITEE').count(),
        'rejetees': reclamations.filter(statut='REJETEE').count(),
    }
    
    return render(request, "notes/gerer_reclamations.html", {
        'reclamations': reclamations,
        'cours_id': cours_id,
        'stats': stats,
    })

def traiter_reclamation(request, reclamation_id):
    """Vue pour traiter une réclamation"""
    if request.user.role not in ["PROFESSEUR", "ADMIN"]:
        messages.error(request, "Accès réservé aux professeurs et administrateurs")
        return redirect('login')
    
    reclamation = get_object_or_404(Reclamation, id=reclamation_id)
    
    if request.method == "POST":
        action = request.POST.get('action')
        reponse = request.POST.get('reponse', '').strip()
        
        if action == 'traiter':
            reclamation.statut = 'TRAITEE'
            reclamation.reponse = reponse
            reclamation.date_traitement = timezone.now()
            
            nouvelle_note = request.POST.get('nouvelle_note')
            if nouvelle_note:
                try:
                    reclamation.note.valeur = float(nouvelle_note)
                    reclamation.note.save()
                except ValueError:
                    pass
            
            reclamation.save()
            messages.success(request, "✅ Réclamation traitée avec succès")
            
        elif action == 'rejeter':
            reclamation.statut = 'REJETEE'
            reclamation.reponse = reponse
            reclamation.date_traitement = timezone.now()
            reclamation.save()
            messages.success(request, "✅ Réclamation rejetée")
        
        return redirect('gerer_reclamations')
    
    return render(request, "notes/traiter_reclamation.html", {
        'reclamation': reclamation,
    })

def detail_reclamation(request, reclamation_id):
    """Vue pour voir les détails d'une réclamation"""
    if request.user.role not in ["PROFESSEUR", "ADMIN"]:
        messages.error(request, "Accès réservé aux professeurs et administrateurs")
        return redirect('login')
    
    reclamation = get_object_or_404(Reclamation, id=reclamation_id)
    
    return render(request, "notes/detail_reclamation.html", {
        'reclamation': reclamation,
    })