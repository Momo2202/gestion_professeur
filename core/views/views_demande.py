# demande_compte_views.py
from django.shortcuts import render, redirect
from django.contrib import messages
from core.models.demande_compte_model import DemandeCompte
from core.models.classe_model import Classe

def demande_compte(request):
    classes = Classe.objects.all()
    if request.method == "POST":
        classe_id = request.POST.get("classe")
        classe = Classe.objects.get(id=classe_id)
        DemandeCompte.objects.create(
            prenom=request.POST['prenom'],
            nom=request.POST['nom'],
            email=request.POST['email'],
            mot_de_passe=request.POST['mot_de_passe'],
            classe=classe
        )

        messages.success(request, "Votre demande de compte a été envoyée avec succès !")
        return redirect("demande_compte")
    
    return render(request, "auth/demande_compte.html", {"classes": classes})