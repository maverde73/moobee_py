import requests
import json
from bs4 import BeautifulSoup

def fetch_microsoft_certifications():
    """
    Recupera le certificazioni Microsoft dal Catalog API
    """
    url = "https://learn.microsoft.com/api/catalog/"
    try:
        response = requests.get(url, timeout=15)
        response.raise_for_status()
        data = response.json()
        certs = []
        for item in data.get("certifications", []):
            certs.append({
                "name": item.get("title"),
                "provider": "Microsoft",
                "url": f"https://learn.microsoft.com/credentials/certifications/{item.get('slug')}",
                "category": "Cloud / General IT"
            })
        return certs
    except Exception as e:
        print("Errore fetch Microsoft:", e)
        return []


def fetch_credential_engine():
    """
    Recupera credenziali dal Credential Engine Registry (esempio semplificato)
    """
    url = "https://credentialengineregistry.org/ce-registry/api/ce-registry/credentials"
    try:
        response = requests.get(url, timeout=15)
        response.raise_for_status()
        data = response.json()
        certs = []
        for item in data.get("results", [])[:20]:  # solo primi 20 per esempio
            certs.append({
                "name": item.get("ceterms:name", {}).get("en", [""])[0],
                "provider": item.get("ceterms:ownedBy", [{}])[0].get("ceterms:name", {}).get("en", [""])[0],
                "url": item.get("ceterms:url", ""),
                "category": "General / Mixed"
            })
        return certs
    except Exception as e:
        print("Errore fetch Credential Engine:", e)
        return []


def fetch_aws_certifications():
    """
    Scraping della pagina AWS Certification
    """
    url = "https://aws.amazon.com/certification/"
    try:
        response = requests.get(url, timeout=15)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")
        certs = []
        for a in soup.select("a.lb-txt-none.lb-txt-16.lb-txt-bold"):
            name = a.get_text(strip=True)
            link = a.get("href")
            if not link.startswith("http"):
                link = "https://aws.amazon.com" + link
            certs.append({
                "name": name,
                "provider": "AWS",
                "url": link,
                "category": "Cloud"
            })
        return certs
    except Exception as e:
        print("Errore fetch AWS:", e)
        return []


def fetch_cisco_certifications():
    """
    Scraping Cisco Certifications
    """
    url = "https://www.cisco.com/c/en/us/training-events/training-certifications/certifications.html"
    try:
        response = requests.get(url, timeout=15)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")
        certs = []
        for a in soup.select("a.cds-cta-link"):
            name = a.get_text(strip=True)
            link = a.get("href")
            if link and not link.startswith("http"):
                link = "https://www.cisco.com" + link
            if name:
                certs.append({
                    "name": name,
                    "provider": "Cisco",
                    "url": link,
                    "category": "Networking"
                })
        return certs
    except Exception as e:
        print("Errore fetch Cisco:", e)
        return []


def main():
    all_certs = []
    all_certs.extend(fetch_microsoft_certifications())
    all_certs.extend(fetch_credential_engine())
    all_certs.extend(fetch_aws_certifications())
    all_certs.extend(fetch_cisco_certifications())

    # Salva su file JSON
    with open("certifications.json", "w", encoding="utf-8") as f:
        json.dump(all_certs, f, indent=2, ensure_ascii=False)

    print(f"✅ Raccolte {len(all_certs)} certificazioni, salvate in certifications.json")


if __name__ == "__main__":
    main()
