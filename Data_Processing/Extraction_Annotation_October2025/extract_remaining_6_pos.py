"""
Tool: Extraction_Annotation_October2025
Category: Data Processing
Description: A component of the Extraction_Annotation_October2025 tool.
"""

import json
import os

base_dir = r"c:\Users\Henry\Desktop\Extraction_Annotation_October2025"
output_dir = os.path.join(base_dir, "output", "completed")

# Remaining 6 POs extracted data
pos_data = {
    "c5ab2779-f0a0-4d96-ac1b-196f00c99443": {
        "purchaseOrderNumber": "N179451",
        "purchaseOrderDate": "2025-10-02 00:00:00",
        "totalValue": {"amount": "4358843.84", "currency": "MXN"},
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
                "description": "HOOK FLEX-ZONE 75MM VELCRO",
                "individualQuantity": "64800.00",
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
                "totalValue": {"amount": "699840.00", "currency": "MXN"},
                "unitValue": {"amount": "10.80", "currency": "MXN"},
                "po_number": "2403279",
                "invoice_number": "str",
                "identificationNumbers": "dict[str, str | list]"
            },
            {
                "description": "VELCRO FASTENING TAPE 199MM MESH 2X15MM",
                "individualQuantity": "194000.00",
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
                "totalValue": {"amount": "1633480.00", "currency": "MXN"},
                "unitValue": {"amount": "8.42", "currency": "MXN"},
                "po_number": "3445578",
                "invoice_number": "str",
                "identificationNumbers": "dict[str, str | list]"
            },
            {
                "description": "FLEXZONE 150 MM 2X23MM",
                "individualQuantity": "129600.00",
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
                "totalValue": {"amount": "1424304.00", "currency": "MXN"},
                "unitValue": {"amount": "10.99", "currency": "MXN"},
                "po_number": "3445789",
                "invoice_number": "str",
                "identificationNumbers": "dict[str, str | list]"
            }
        ],
        "paymentTerms": "120 DIAS NETOS PRESENTACION FACTURA",
        "incoterm": "ENTREGA EN PLANTA KCM"
    },
    "d6b0c20d-8238-4924-b0c8-7a4758c98168": {
        "purchaseOrderNumber": "N179513",
        "purchaseOrderDate": "2025-10-03 00:00:00",
        "totalValue": {"amount": "2419175.94", "currency": "MXN"},
        "seller": {
            "name": "FIBERS MEXICO HOLDINGS S DE RL DE CV",
            "address": {
                "street": "BOULEVARD DIAZ ORDAZKM 333 66210 PEDRO DE LOS GARZA GARCIA",
                "city": "SAN PEDRO GARZA GARCIA",
                "country": "MX",
                "state": "NUEVO LEON",
                "postalCode": "str",
                "rawAddress": "BOULEVARD DIAZ ORDAZKM 333 66210 PEDRO DE LOS GARZA GARCIA NUEVO LEON"
            },
            "taxId": "str",
            "contact": {"name": "LAURA VARGAS RODRIGUEZ", "email": "str"}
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
                "description": "LICRA XR-620 P/FLAPS NACIONAL",
                "individualQuantity": "11000.00",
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
                "totalValue": {"amount": "1490390.00", "currency": "MXN"},
                "unitValue": {"amount": "135.49", "currency": "MXN"},
                "po_number": "3401055",
                "invoice_number": "str",
                "identificationNumbers": "dict[str, str | list]"
            },
            {
                "description": "LYCRA 800 DTEX",
                "individualQuantity": "3000.00",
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
                "totalValue": {"amount": "406470.00", "currency": "MXN"},
                "unitValue": {"amount": "135.49", "currency": "MXN"},
                "po_number": "3401065",
                "invoice_number": "str",
                "identificationNumbers": "dict[str, str | list]"
            },
            {
                "description": "LYCRAHYFIT XR-470 P-MAYA BAY",
                "individualQuantity": "975.00",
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
                "totalValue": {"amount": "132102.75", "currency": "MXN"},
                "unitValue": {"amount": "135.49", "currency": "MXN"},
                "po_number": "3401081",
                "invoice_number": "str",
                "identificationNumbers": "dict[str, str | list]"
            },
            {
                "description": "LYCRA HYFIT FIBER AZUL 800 DTEX",
                "individualQuantity": "325.00",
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
                "totalValue": {"amount": "56533.75", "currency": "MXN"},
                "unitValue": {"amount": "173.95", "currency": "MXN"},
                "po_number": "3401082",
                "invoice_number": "str",
                "identificationNumbers": "dict[str, str | list]"
            }
        ],
        "paymentTerms": "120 DIAS NETOS PRESENTACION FACTURA",
        "incoterm": "ENTREGA EN PLANTA KCM"
    },
    "dd01e78b-5aec-4da0-aa2a-7c6abc64cad1": {
        "purchaseOrderNumber": "OC03461418",
        "purchaseOrderDate": "2025-10-06 00:00:00",
        "totalValue": {"amount": "24766.00", "currency": "MXN"},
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
                "description": "AQUENCE SEAL 104D",
                "individualQuantity": "1000.00",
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
                "totalValue": {"amount": "21350.00", "currency": "MXN"},
                "unitValue": {"amount": "21.35", "currency": "MXN"},
                "po_number": "2105216",
                "invoice_number": "str",
                "identificationNumbers": "dict[str, str | list]"
            }
        ],
        "paymentTerms": "90 DIAS NETOS PRESENTACION FACTURA",
        "incoterm": "ENTREGA EN PLANTA KCM"
    },
    "f36ba032-0814-4386-8342-35127e6d49be": {
        "purchaseOrderNumber": "OC03387302",
        "purchaseOrderDate": "2025-08-28 00:00:00",
        "totalValue": {"amount": "1122880.00", "currency": "MXN"},
        "seller": {
            "name": "CellMark Paper SA de CV",
            "address": {
                "street": "Insurgentes Sur #2375, Piso 6, Col. San Angel Alc. Alvaro Obregon",
                "city": "Ciudad de Mexico",
                "country": "MX",
                "state": "Ciudad de Mexico",
                "postalCode": "01000",
                "rawAddress": "Insurgentes Sur #2375, Piso 6 Col. San Angel Alc. Alvaro Obregon Ciudad de Mexico, Ciudad de Mexico 01000 MEXICO"
            },
            "taxId": "str",
            "contact": {"name": "Jorge Chapela", "email": "str"}
        },
        "buyer": {
            "name": "KIMBERLY CLARK DE MEXICO, S.A.B. DE C.V.",
            "address": {
                "street": "Av. Jaime Balmes #8 Piso 9 Int. 901 A 940 Col. Los Morales Polanco",
                "city": "Ciudad de Mexico",
                "country": "MX",
                "state": "Miguel Hidalgo",
                "postalCode": "11510",
                "rawAddress": "Av. Jaime Balmes #8 Piso 9 Int. 901 A 940 Col. Los Morales Polanco Miguel Hidalgo, Ciudad de Mexico, 11510 MEXICO"
            },
            "taxId": "KCM810226DEA",
            "contact": {"name": "str", "email": "str"}
        },
        "items": [
            {
                "description": "SBS mixto / TMP",
                "individualQuantity": "176.00",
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
                "weightUnitOfMeasure": "MT",
                "totalValue": {"amount": "968000.00", "currency": "MXN"},
                "unitValue": {"amount": "5500.00", "currency": "MXN"},
                "po_number": "str",
                "invoice_number": "str",
                "identificationNumbers": "dict[str, str | list]"
            }
        ],
        "paymentTerms": "30 Days Net",
        "incoterm": "DAP BAJIO (SAN JUAN DEL RIO)"
    },
    "fc028bdb-ed7a-4772-ba91-19be95ce781c": {
        "purchaseOrderNumber": "X178072",
        "purchaseOrderDate": "2025-06-10 00:00:00",
        "totalValue": {"amount": "76500.00", "currency": "DLS"},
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
                "individualQuantity": "90.00",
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
                "totalValue": {"amount": "76500.00", "currency": "DLS"},
                "unitValue": {"amount": "850.00", "currency": "DLS"},
                "po_number": "0120219",
                "invoice_number": "str",
                "identificationNumbers": "dict[str, str | list]"
            }
        ],
        "paymentTerms": "60 DIAS NETOS FECHA FACTURA",
        "incoterm": "DAP LAREDO, TX"
    },
    "fdd2efb8-1ccd-44a9-81b1-36c35720ff68": {
        "purchaseOrderNumber": "OC03418352",
        "purchaseOrderDate": "2025-09-26 00:00:00",
        "totalValue": {"amount": "172626.18", "currency": "EUR"},
        "seller": {
            "name": "ALBEA POLAND SP. Z O.O.",
            "address": {
                "street": "Manewrowa 6/10 6-10",
                "city": "LODZ",
                "country": "PL",
                "state": "str",
                "postalCode": "92-517",
                "rawAddress": "Manewrowa 6/10 6-10, 92-517LODZ, POLONIA (REPUBLICA DE)"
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
            "contact": {"name": "RODRIGUEZ VAN LIER JESUS RICARDO", "email": "str"}
        },
        "items": [
            {
                "description": "Code 62217481 APPLICATOR BARREL SIZE 2 SHORTER PETALS",
                "individualQuantity": "1865.60",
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
                "weightUnitOfMeasure": "MILL",
                "totalValue": {"amount": "45632.58", "currency": "EUR"},
                "unitValue": {"amount": "24.46", "currency": "EUR"},
                "po_number": "62217481",
                "invoice_number": "str",
                "identificationNumbers": "dict[str, str | list]"
            },
            {
                "description": "Code 62217482 APPLICATOR BARREL SIZE 3 SHORTER PETALS",
                "individualQuantity": "2534.40",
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
                "weightUnitOfMeasure": "MILL",
                "totalValue": {"amount": "70963.20", "currency": "EUR"},
                "unitValue": {"amount": "28.00", "currency": "EUR"},
                "po_number": "62217482",
                "invoice_number": "str",
                "identificationNumbers": "dict[str, str | list]"
            },
            {
                "description": "Code 62217483 APPLICATOR PLUNGER NEW",
                "individualQuantity": "4320.00",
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
                "weightUnitOfMeasure": "MILL",
                "totalValue": {"amount": "56030.40", "currency": "EUR"},
                "unitValue": {"amount": "12.97", "currency": "EUR"},
                "po_number": "62217483",
                "invoice_number": "str",
                "identificationNumbers": "dict[str, str | list]"
            }
        ],
        "paymentTerms": "120 DIAS NETOS FECHA FACTURA",
        "incoterm": "EXW"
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
print(f"Total completed so far: {4 + count}/10")
