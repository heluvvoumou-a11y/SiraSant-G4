from django.test import TestCase, override_settings

from accounts.models import User

from .models import Patient


class ApiPatientsTest(TestCase):
    def setUp(self):
        User.objects.create_user(username="accueil", password="Secret-123", role=User.Role.RECEPTIONNISTE)
        User.objects.create_user(username="infirmier", password="Secret-123", role=User.Role.INFIRMIER)
        self.patient = {"nom": "Diarra", "prenom": "Awa", "sexe": "F",
                        "date_naissance": "2000-01-15", "telephone": "70000001"}

    def jeton(self, nom):
        reponse = self.client.post("/api/connexion/", {"username": nom, "password": "Secret-123"},
                                   content_type="application/json")
        return {"HTTP_AUTHORIZATION": "Bearer " + reponse.json()["jeton"]}

    def post(self, url, donnees, entetes):
        return self.client.post(url, donnees, content_type="application/json", **entetes)

    def test_parcours_accueil(self):
        h = self.jeton("accueil")
        creation = self.post("/api/patients/", self.patient, h)
        self.assertEqual(creation.status_code, 201)
        self.assertRegex(creation.json()["numero_dossier"], r"^BKD-\d{4}-\d{5}$")
        self.assertEqual(self.post("/api/patients/", self.patient, h).status_code, 400)
        url = f"/api/patients/{creation.json()['id']}/"
        self.assertEqual(self.post(url + "visites/", {"service": "CPN"}, h).status_code, 201)
        self.assertEqual(len(self.client.get(url, **h).json()["visites"]), 1)
        liste = self.client.get("/api/patients/", {"q": "Diarra Awa"}, **h).json()
        self.assertEqual(len(liste["patients"]), 1)

    def test_infirmier_lit_sans_creer(self):
        patient = Patient.objects.create(**self.patient)
        h = self.jeton("infirmier")
        self.assertEqual(self.client.get(f"/api/patients/{patient.pk}/", **h).status_code, 200)
        self.assertEqual(self.post("/api/patients/", self.patient, h).status_code, 403)
        self.assertEqual(self.post(f"/api/patients/{patient.pk}/visites/", {"service": "CPN"}, h).status_code, 403)

    def test_sans_jeton(self):
        self.assertEqual(self.client.get("/api/patients/").status_code, 401)

    @override_settings(DEBUG=True)
    def test_cors_local_seulement(self):
        ok = self.client.options("/api/patients/", HTTP_ORIGIN="http://localhost:5000")
        self.assertEqual(ok["Access-Control-Allow-Origin"], "http://localhost:5000")
        non = self.client.options("/api/patients/", HTTP_ORIGIN="http://exemple.com")
        self.assertNotIn("Access-Control-Allow-Origin", non)
