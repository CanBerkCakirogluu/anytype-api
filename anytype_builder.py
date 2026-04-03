import json
import re
import uuid
import os
import zipfile

def scripti_calistir():
    # ---------------------------------------------------------
    # 1. AYARLAR VE KLASÖR YAPISI
    # ---------------------------------------------------------
    karakter_dosyasi = "karakterler.json"
    base_zip = "Karakter_Base.zip"
    cikti_zip = "Import_Hazir.zip"
    input_klasor = "bolumler" # .txt dosyalarının olduğu klasör
    SPACE_ID = "bafyreiclq27zz5qp7i7kkvuajzso5oerla2kyotsvqh2iwhizqf3zlq444.2awaxxbe06ylf"

    if not os.path.exists(base_zip):
        print(f"HATA: '{base_zip}' bulunamadı!")
        return
    
    if not os.path.exists(input_klasor):
        os.makedirs(input_klasor)
        print(f"BİLGİ: '{input_klasor}' klasörü oluşturuldu. Lütfen .txt dosyalarınızı içine koyun.")
        return

    # ---------------------------------------------------------
    # 2. KARAKTER VERİLERİNİ YÜKLEME
    # ---------------------------------------------------------
    with open(karakter_dosyasi, "r", encoding="utf-8") as f:
        data = json.load(f)

    karakter_sozlugu = {}
    for char in data.get("characters", []):
        obj_id = char.get("objectId")
        if obj_id:
            if char.get("name"): karakter_sozlugu[char.get("name")] = obj_id
            if char.get("alias"): karakter_sozlugu[char.get("alias")] = obj_id

    aranacak_kelimeler = sorted(karakter_sozlugu.keys(), key=len, reverse=True)

    # ---------------------------------------------------------
    # 3. TXT DOSYALARINI TARAMA VE İŞLEME
    # ---------------------------------------------------------
    olusturulan_nesneler = {}
    txt_dosyalari = [f for f in os.listdir(input_klasor) if f.endswith('.txt')]

    if not txt_dosyalari:
        print(f"HATA: '{input_klasor}' klasöründe hiç .txt dosyası bulunamadı.")
        return

    for dosya_adi in txt_dosyalari:
        with open(os.path.join(input_klasor, dosya_adi), "r", encoding="utf-8") as f:
            ham_metin = f.read()

        sayfa_id = "bafyre" + uuid.uuid4().hex[:40]
        all_mentions = set()
        blocks = []
        
        # Temizlik: @ işaretlerini siler ve satırlara böler
        temiz_metin = ham_metin.replace("@", "").splitlines()
        bolum_basligi = dosya_adi.replace(".txt", "")

        # Sayfa İskeleti (Başlık ve Header)
        blocks.append({"id": sayfa_id, "childrenIds": ["header"]})
        blocks.append({"id": "header", "childrenIds": ["title", "featuredRelations"], "layout": {"style": "Header"}})
        blocks.append({"id": "title", "text": {"text": bolum_basligi, "style": "Title"}})
        blocks.append({"id": "featuredRelations", "featuredRelations": {}})

        for satir in temiz_metin:
            satir = satir.strip()
            if not satir: continue

            block_id = uuid.uuid4().hex[:24]

            # A) Divider (Ayırıcı Çizgi)
            if satir == "***":
                blocks.append({"id": block_id, "div": {"style": "Line"}})
                blocks[0]["childrenIds"].append(block_id)
                continue

            # B) Belirteç (Callout)
            if satir.startswith('"'):
                div_id = "div-" + uuid.uuid4().hex[:24]
                blocks.append({"id": div_id, "childrenIds": [block_id], "layout": {"style": "Div"}})
                blocks.append({"id": block_id, "text": {"text": satir, "style": "Callout", "marks": {"marks": []}}})
                blocks[0]["childrenIds"].append(div_id)
                continue

            # C) Normal Paragraf ve Karakter Bağlantıları (Mention)
            current_marks = []
            islenmis_bolgeler = []
            for kelime in aranacak_kelimeler:
                obj_id = karakter_sozlugu[kelime]
                for match in re.finditer(r'\b' + re.escape(kelime) + r'\b', satir):
                    bas, bit = match.start(), match.end()
                    if not any(b <= bas < bi or b < bit <= bi for b, bi in islenmis_bolgeler):
                        current_marks.append({"range": {"from": bas, "to": bit}, "type": "Mention", "param": obj_id})
                        all_mentions.add(obj_id)
                        islenmis_bolgeler.append((bas, bit))

            blocks.append({
                "id": block_id,
                "text": {"text": satir, "style": "Paragraph", "marks": {"marks": current_marks}}
            })
            blocks[0]["childrenIds"].append(block_id)

        # Sayfa Detayları ve Emoji
        anytype_json = {
            "sbType": "Page",
            "snapshot": {
                "data": {
                    "blocks": blocks,
                    "details": {
                        "id": sayfa_id,
                        "name": bolum_basligi,
                        "iconEmoji": "✏️",
                        "mentions": list(all_mentions),
                        "links": list(all_mentions),
                        "spaceId": SPACE_ID,
                        "type": "ot-page"
                    }
                }
            }
        }
        olusturulan_nesneler[sayfa_id] = anytype_json

    # ---------------------------------------------------------
    # 4. ZIP PAKETLEME (TEMİZ İÇERİK FİLTRESİ)
    # ---------------------------------------------------------
    with zipfile.ZipFile(base_zip, 'r') as zin:
        with zipfile.ZipFile(cikti_zip, 'w', zipfile.ZIP_DEFLATED) as zout:
            for item in zin.infolist():
                # Sadece nesne verilerini alarak duplikasyonu engeller
                if item.filename.startswith('objects/'):
                    zout.writestr(item, zin.read(item.filename))
            
            # Her bir bölümü ayrı bir pb.json olarak enjekte et
            for s_id, j_data in olusturulan_nesneler.items():
                zout.writestr(f"objects/{s_id}.pb.json", json.dumps(j_data, ensure_ascii=False, indent=2))

    print(f"TAMAMLANDI! {len(txt_dosyalari)} dosya işlendi.")
    print(f"Çıktı: {cikti_zip}")

if __name__ == "__main__":
    scripti_calistir()