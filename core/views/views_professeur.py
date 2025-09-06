from django.shortcuts import render, redirect
from django.contrib.auth import get_user_model
from core.models.etudiant_model import Etudiant
from core.models.demande_compte_model import DemandeCompte

User = get_user_model()

def liste_demandes(request):
    demandes = DemandeCompte.objects.filter(statut="EN_ATTENTE")
    return render(request, "auth/liste_demandes.html", {"demandes": demandes})

def valider_demande(request, demande_id):
    demande = DemandeCompte.objects.get(id=demande_id)
    user = User.objects.create_user(email=demande.email, password="motdepasse123", role="ETUDIANT")
    Etudiant.objects.create(user=user, prenom=demande.prenom, nom=demande.nom, actif=True)
    demande.statut = "VALIDE"
    demande.save()
    return redirect("liste_demandes")

def refuser_demande(request, demande_id):
    demande = DemandeCompte.objects.get(id=demande_id)
    demande.statut = "REFUSE"
    demande.save()
    return redirect("liste_demandes")

def valider_tout(request):
    demandes = DemandeCompte.objects.filter(statut="EN_ATTENTE")
    for demande in demandes:
        user = User.objects.create_user(email=demande.email, password="motdepasse123", role="ETUDIANT")
        Etudiant.objects.create(user=user, prenom=demande.prenom, nom=demande.nom, actif=True)
        demande.statut = "VALIDE"
        demande.save()
    return redirect("liste_demandes")
