"""
Tool: Extraction_Annotation_October2025
Category: Data Processing
Description: A component of the Extraction_Annotation_October2025 tool.
"""

import json
import os

base_dir = r"c:\Users\Henry\Desktop\Extraction_Annotation_October2025"
output_dir = os.path.join(base_dir, "output", "completed")

# First 4 POs extracted data
pos_data = {
    "276d630c-e3bc-4593-a3b9-4d372656ddd9": {
        "purchaseOrderNumber": "N179468",
        "purchaseOrderDate": "2025-10-02 00:00:00",
        "totalValue": {"amount": "13901440.00", "currency": "MXN"},
        "seller": {
            "name": "VELCRO DE MEXICO, S.A. DE C.V.",
            "address": {
                "street": "AV. INDUSTRIA 102, BODEGA IV-APUEBLO DE LOS REYES",
                "city": "TLALNEPANTLA DE BAZ",
                "country": "MX",
                "state": "MEXICO",
                "postalCode": "54090",
                "rawAddress": "AV. INDUSTRIA 102, BODEGA IV-APUEBLO DE LOS REYES TLALNEPANTLA DE BAZ, MEXICO 54090 MEXICO"
            },
            "taxId": "str",
            "contact": {"name": "DANIEL TRUEBA PEREZ", "email": "str"}
        },
        "buyer": {
            "name": "KIMBERLY CLARK DE MEXICO, S.A.B. DE C.V.",
            "address": {
                "street": "Jaime Balmes 8, Col. LOS MORALES POLANCO",
                "city": "Ciudad de México",
                "country": "MX",
                "state": "Del. MIGUEL HIDALGO",
                "postalCode": "11510",
                "rawAddress": "Jaime Balmes 8, Col. LOS MORALES POLANCO, Del. MIGUEL HIDALGO, Ciudad de México C.P. 11510"
            },
            "taxId": "KCM810226DEA",
            "contact": {"name": "SALINAS PEREZ KARLA MARIA", "email": "str"}
        },
        "items": [
            {
                "description": "HOOK HTH-877 2 X 25 MM VELCRO NACIONAL",
                "individualQuantity": "280000.00",
                "packagedQuantity": "str",
                "packageType": "str",
                "packageLength": "str",
                "packageWidth": "str",
                "packageHeight": "str",
                "packagedGrossWeight": "str",
                "packagedNetWeight": "str",
                "container_number": "str",
                "isHazardousMaterial": "bool",
                "categoryDescription": "str",
                "htsCode": "str",
                "hsCode": "str",
                "weightUnitOfMeasure": "MT2",
                "totalValue": {"amount": "3794000.00", "currency": "MXN"},
                "unitValue": {"amount": "13.55", "currency": "MXN"},
                "po_number": "2403237",
                "invoice_number": "str",
                "identificationNumbers": "dict[str, str | list]"
            },
            {
                "description": "HOOK FLEX-ZONE 75MM VELCRO",
                "individualQuantity": "197000.00",
                "packagedQuantity": "str",
                "packageType": "str",
                "packageLength": "str",
                "packageWidth": "str",
                "packageHeight": "str",
                "packagedGrossWeight": "str",
                "packagedNetWeight": "str",
                "container_number": "str",
                "isHazardousMaterial": "bool",
                "categoryDescription": "str",
                "htsCode": "str",
                "hsCode": "str",
                "weightUnitOfMeasure": "MT2",
                "totalValue": {"amount": "2127600.00", "currency": "MXN"},
                "unitValue": {"amount": "10.80", "currency": "MXN"},
                "po_number": "2403279",
                "invoice_number": "str",
                "identificationNumbers": "dict[str, str | list]"
            },
            {
                "description": "VELCRO FASTENING TAPE 199MM MESH 2X15MM",
                "individualQuantity": "720000.00",
                "packagedQuantity": "str",
                "packageType": "str",
                "packageLength": "str",
                "packageWidth": "str",
                "packageHeight": "str",
                "packagedGrossWeight": "str",
                "packagedNetWeight": "str",
                "container_number": "str",
                "isHazardousMaterial": "bool",
                "categoryDescription": "str",
                "htsCode": "str",
                "hsCode": "str",
                "weightUnitOfMeasure": "MT2",
                "totalValue": {"amount": "6062400.00", "currency": "MXN"},
                "unitValue": {"amount": "8.42", "currency": "MXN"},
                "po_number": "3445578",
                "invoice_number": "str",
                "identificationNumbers": "dict[str, str | list]"
            }
        ],
        "paymentTerms": "120 DIAS NETOS PRESENTACION FACTURA",
        "incoterm": "ENTREGA EN PLANTA KCM"
    },
    "47b7955c-f45a-4d78-92e5-01d20e73d278": {
        "purchaseOrderNumber": "OC03461419",
        "purchaseOrderDate": "2025-10-06 00:00:00",
        "totalValue": {"amount": "141520.00", "currency": "MXN"},
        "seller": {
            "name": "HENKEL CAPITAL, S.A. DE C.V.",
            "address": {
                "street": "BLVD MAGNOCENTRO 8, P-2HUIXQUILUCAN DE DEGOLLADO CENTRO",
                "city": "HUIXQUILUCAN",
                "country": "MX",
                "state": "MEXICO",
                "postalCode": "52760",
                "rawAddress": "BLVD MAGNOCENTRO 8, P-2HUIXQUILUCAN DE DEGOLLADO CENTRO HUIXQUILUCAN, MEXICO 52760 MEXICO"
            },
            "taxId": "str",
            "contact": {"name": "GABRIELA MILAN", "email": "str"}
        },
        "buyer": {
            "name": "KIMBERLY CLARK DE MEXICO, S.A.B. DE C.V.",
            "address": {
                "street": "Jaime Balmes 8, Col. LOS MORALES POLANCO",
                "city": "Ciudad de México",
                "country": "MX",
                "state": "Del. MIGUEL HIDALGO",
                "postalCode": "11510",
                "rawAddress": "Jaime Balmes 8, Col. LOS MORALES POLANCO, Del. MIGUEL HIDALGO, Ciudad de México C.P. 11510"
            },
            "taxId": "KCM810226DEA",
            "contact": {"name": "BRIGIDO CASTRO AARON", "email": "str"}
        },
        "items": [
            {
                "description": "AQUENCE SEAL L0210",
                "individualQuantity": "5000.00",
                "packagedQuantity": "str",
                "packageType": "str",
                "packageLength": "str",
                "packageWidth": "str",
                "packageHeight": "str",
                "packagedGrossWeight": "str",
                "packagedNetWeight": "str",
                "container_number": "str",
                "isHazardousMaterial": "bool",
                "categoryDescription": "str",
                "htsCode": "str",
                "hsCode": "str",
                "weightUnitOfMeasure": "KGS",
                "totalValue": {"amount": "122000.00", "currency": "MXN"},
                "unitValue": {"amount": "24.40", "currency": "MXN"},
                "po_number": "2105239",
                "invoice_number": "str",
                "identificationNumbers": "dict[str, str | list]"
            }
        ],
        "paymentTerms": "90 DIAS NETOS PRESENTACION FACTURA",
        "incoterm": "ENTREGA EN PLANTA KCM"
    },
    "bf401665-1f32-42f2-8255-1a1e2bd08d76": {
        "purchaseOrderNumber": "X178072",
        "purchaseOrderDate": "2025-06-10 00:00:00",
        "totalValue": {"amount": "136000.00", "currency": "DLS"},
        "seller": {
            "name": "DRYDEN FIBRE NORTH AMERICA, LLC",
            "address": {
                "street": "CUTTERMILL ROAD 80",
                "city": "GREAT NECK",
                "country": "US",
                "state": "NY",
                "postalCode": "11021",
                "rawAddress": "CUTTERMILL ROAD 80, GREAT NECK, NY 11021, ESTADOS UNIDOS DE AMERICA"
            },
            "taxId": "str",
            "contact": {"name": "str", "email": "str"}
        },
        "buyer": {
            "name": "KIMBERLY CLARK DE MEXICO, S.A.B. DE C.V.",
            "address": {
                "street": "Jaime Balmes 8, Col. LOS MORALES POLANCO",
                "city": "Ciudad de México",
                "country": "MX",
                "state": "Del. MIGUEL HIDALGO",
                "postalCode": "11510",
                "rawAddress": "Jaime Balmes 8, Col. LOS MORALES POLANCO, Del. MIGUEL HIDALGO, Ciudad de México C.P. 11510"
            },
            "taxId": "KCM810226DEA",
            "contact": {"name": "RENDON GONZALEZ LESLIE FABIOLA", "email": "str"}
        },
        "items": [
            {
                "description": "CEL SOFT NORTENA DRYDEN FSC CW",
                "individualQuantity": "160.00",
                "packagedQuantity": "str",
                "packageType": "str",
                "packageLength": "str",
                "packageWidth": "str",
                "packageHeight": "str",
                "packagedGrossWeight": "str",
                "packagedNetWeight": "str",
                "container_number": "str",
                "isHazardousMaterial": "bool",
                "categoryDescription": "str",
                "htsCode": "str",
                "hsCode": "str",
                "weightUnitOfMeasure": "TON",
                "totalValue": {"amount": "136000.00", "currency": "DLS"},
                "unitValue": {"amount": "850.00", "currency": "DLS"},
                "po_number": "0120219",
                "invoice_number": "str",
                "identificationNumbers": "dict[str, str | list]"
            }
        ],
        "paymentTerms": "60 DIAS NETOS FECHA FACTURA",
        "incoterm": "DAP LAREDO, TX"
    },
    "c37e6f1f-8675-4620-9dec-da8d3df7d370": {
        "purchaseOrderNumber": "N179560",
        "purchaseOrderDate": "2025-10-03 00:00:00",
        "totalValue": {"amount": "182688.31", "currency": "DLS"},
        "seller": {
            "name": "NOVA TRADING AND FORWARDING GROUP S.A. DE C.V.",
            "address": {
                "street": "CAMINO REAL DE CALACOAYA 152, 1ER PISO-OFICINA 4CALACOAYA",
                "city": "ATIZAPAN DE ZARAGOZA",
                "country": "MX",
                "state": "MEXICO",
                "postalCode": "str",
                "rawAddress": "CAMINO REAL DE CALACOAYA 152, 1ER PISO-OFICINA 4CALACOAYA ATIZAPAN DE ZARAGOZA, MEXICO"
            },
            "taxId": "str",
            "contact": {"name": "str", "email": "str"}
        },
        "buyer": {
            "name": "KIMBERLY CLARK DE MEXICO, S.A.B. DE C.V.",
            "address": {
                "street": "Jaime Balmes 8, Col. LOS MORALES POLANCO",
                "city": "Ciudad de México",
                "country": "MX",
                "state": "Del. MIGUEL HIDALGO",
                "postalCode": "11510",
                "rawAddress": "Jaime Balmes 8, Col. LOS MORALES POLANCO, Del. MIGUEL HIDALGO, Ciudad de México C.P. 11510"
            },
            "taxId": "KCM810226DEA",
            "contact": {"name": "SALINAS PEREZ KARLA MARIA", "email": "str"}
        },
        "items": [
            {
                "description": "ELASTANO HUAFON 800 DTEX NACIONAL",
                "individualQuantity": "18144.00",
                "packagedQuantity": "str",
                "packageType": "str",
                "packageLength": "str",
                "packageWidth": "str",
                "packageHeight": "str",
                "packagedGrossWeight": "str",
                "packagedNetWeight": "str",
                "container_number": "str",
                "isHazardousMaterial": "bool",
                "categoryDescription": "str",
                "htsCode": "str",
                "hsCode": "str",
                "weightUnitOfMeasure": "KGS",
                "totalValue": {"amount": "157489.92", "currency": "DLS"},
                "unitValue": {"amount": "8.68", "currency": "DLS"},
                "po_number": "3401116",
                "invoice_number": "str",
                "identificationNumbers": "dict[str, str | list]"
            }
        ],
        "paymentTerms": "60 DIAS NETOS PRESENTACION FACTURA",
        "incoterm": "ENTREGA EN PLANTA KCM"
    }
}

# Write all PO files
count = 0
for po_id, data in pos_data.items():
    filepath = os.path.join(output_dir, f"{po_id}.json")
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=4, ensure_ascii=False)
    print(f"Created: {po_id}.json")
    count += 1

print(f"\nCompleted: {count} Purchase Orders written")
