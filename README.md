# Etriye Gözü

Beton dökülmeden önce kolondaki deprem donatısını telefon görüntüsünden ölçmeyi amaçlayan yapay zekâ projesi.

**GAZİ AI TECH 2026:** 1.035 başvuru arasında ön değerlendirme birincisi (96,25/100), finalist.

## Sorun

Kolondaki etriyelerin uçları 135° bükülmelidir. 90° bükülen kanca depremde açılabilir ve kolon dayanımını kaybeder. Beton döküldükten sonra bu hata görülemez; bugünkü kontrol ise gözle yapılıyor.

## Çözüm fikri

1. Donatıya basılı ölçek işaretli (ChArUco) bir aparat takılır, kameranın konumu buradan bulunur.
2. Bölütleme ve anahtar nokta modelleri demirleri ve kanca uçlarını ayırır.
3. Kanca açısı ve boyu, iki farklı açıdan çekilmiş kareden üç boyutlu hesaplanır.
4. Sonuç TBDY 2018 kurallarıyla karşılaştırılır. Emin olunmayan yere "ölçülemedi" denir.

![3B baskı kiti](gorseller/3b-kit.png)

## Tek fotoğraf neden yetmiyor?

Bunu 20.000 rastgele kanca ve kamera konumuyla sınadım. Bakış açısı yüzünden 90° kanca, fotoğrafta 135° gibi görünebiliyor.

| Yöntem (2 piksel nokta hatası) | 90° kancayı 135° sanma | Ortalama açı hatası |
| --- | --- | --- |
| Tek görüntü | %11,6 (sığ bakışta %44) | 17,1° |
| Tek görüntü + kamera konumu + düzlem varsayımı | %0,6 | 1,8° |
| **İki görüntü, 3B üçgenleme** | **%0** | **1,7°** |

![Yanlış kabul oranı](gorseller/yanlis-kabul.png)

## Çalıştırma

```bash
pip install -r requirements.txt
python benzetim/kanca_acisi.py sonuc.json 20000     # yaklaşık 40 saniye
```

Rastgele sayı tohumu sabit olduğu için aynı sonuçlar çıkar. Varsayımlar betiğin başında yazılı.

## Bu depoda ne var, ne yok

| Klasör | İçerik |
| --- | --- |
| `benzetim` | Kanca açısı benzetimi ve sonuçları |
| `3b-baski` | Final standı için hazırlanan STL dosyaları ve ChArUco etiketleri |

Proje tasarım aşamasında. Bölütleme modeli henüz eğitilmedi; yukarıdaki sayılar benzetim sonucudur, saha ölçümü değildir.
