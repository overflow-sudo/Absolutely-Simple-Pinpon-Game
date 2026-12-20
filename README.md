# Absolutely Simple Pinpon Game

Gün batımında, çatıdaki masada bir maç. Bilgisayara karşı **Kolay**, **Orta** veya **Zor** seviyesini seç ya da aynı cihazda iki kişi oyna.

![Pinpon sahasının gün batımı manzarası](web/rooftop.webp)

## Tarayıcıda oyna

Projeyi indirip arşivi aç. [web/index.html](web/index.html) dosyasını tarayıcıda aç. Bu sürüm için sunucu, Python veya internet bağlantısı gerekmez. Dosyaları birlikte tut. Bir web sunucusunda çalıştırmak için yalnızca `web/` klasörünün içeriğini aynı dizine koymak yeterli.

Tek bir HTML dosyası oluşturmak için aşağıdaki derleme komutunu kullanabilirsin.

## Masaüstünde oyna

Python 3.12 ile test edildi. Proje kökünde sanal ortam oluştur.

```sh
python -m venv .venv
```

macOS ve Linux'ta `source .venv/bin/activate`, Windows PowerShell'de `.\.venv\Scripts\Activate.ps1` çalıştır. Ardından oyunu başlat.

```sh
python -m pip install -r requirements.txt
python main.py
```

## Kontroller

| İşlem | Tuş veya hareket |
| --- | --- |
| Alt raket | A / D |
| Üst raket | ← / → |
| Tek oyuncuda alt raket | A / D veya ← / → |
| Fare | Basılı tut ve sürükle |
| Dokunmatik tarayıcı | Kendi yarı sahanda sürükle. İki parmak aynı anda kullanılabilir. |
| Menüde gezinme ve seçim | Yön tuşları ve Enter |
| Duraklatma ve devam | Esc veya Boşluk |
| Sesi açma ve kapatma | M |
| Tam ekran | F veya ekrandaki simge, tarayıcı destekliyorsa |

Her oyuncu üç canla başlar. Topu kaçıran bir can kaybeder. Rakibin canı bittiğinde maçı kazanırsın. Topun yönünü değiştirmek için raketin kenarıyla vur. Ralli uzadıkça top hızlanır.

Her beş vuruşta bir kalp belirir. Son vuruşu yapan oyuncu topu kalbe değdirirse bir can kazanır. En fazla dört canın olabilir. Kalp üç vuruş sonra kaybolur. **Rekor**, tek rallideki en yüksek toplam vuruş sayısıdır.

Rekor ve ses tercihi tarayıcıda yerel depolamaya, masaüstünde kullanıcı dizinindeki `.pinpon.json` dosyasına kaydedilir. Depolama kapalıysa oyun oturum boyunca çalışır. Pencere odağı kaybolduğunda maç durur.

## Geliştirme

Masaüstü ve tarayıcı aynı Python kodundan üretilen kuralları, menüleri ve çizimleri kullanır.

| Dosya | Görev |
| --- | --- |
| [model.py](pinpon/model.py) | Maç, top, raket, duvar sekmeleri, canlar ve rakip davranışı. Fizik adımı saniyede 120 kez çalışır. |
| [session.py](pinpon/session.py) | Ekran geçişleri, tuşlar, sabit zaman adımı ve ortak ses dizileri. |
| [view.py](pinpon/view.py), [art.py](pinpon/art.py) | Ekran boyutuna göre yerleşim, düğmeler, piksel yazı tipi ve çizimler. |
| [desktop.py](pinpon/desktop.py) | Pygame CE ile pencere, ses, yerel kayıt ve fare olayları. |
| [player.js](web/player.js) | Canvas, Web Audio, klavye ve çoklu dokunma. |
| [build.py](tools/build.py) | Paylaşılan Python modüllerinden JavaScript ve isteğe bağlı tek dosyalık paket üretimi. |

Paylaşılan modüller PScript'in desteklediği Python alt kümesini kullanır. Platforma özel kütüphaneleri masaüstü veya tarayıcı katmanında tut. `web/game.js` otomatik üretilir. Paylaşılan kodu değiştirdikten sonra bu dosyayı da yeniden üret ve değişikliklere ekle.

```sh
python -m pip install -r requirements-dev.txt
python tools/build.py --standalone dist/Pinpon.html
python tools/build.py --check
python -m unittest discover -s tests -v
```

Node.js kuruluysa testler aynı maçları her iki motorda oynatıp konumları, canları, ses olaylarını ve rallileri karşılaştırır. Masaüstü testleri sanal görüntü ve ses sürücüsü kullanır.

Tarayıcı kontrolleri için isteğe bağlı Playwright testi hem kaynak klasörü hem de tek dosyalık paketi destekler.

```sh
python -m pip install playwright
python -m playwright install chromium
python tests/browser_smoke.py
python tests/browser_smoke.py dist/Pinpon.html
```

Tarayıcı derlemesindeki PScript yardımcı kodunun [lisans metni](web/PScript-LICENSE.txt) dağıtıma dahildir. Piksel yazı tipi ve simgeler kodla çizilir. Arka plan bu sürüm için üretildi. Ses efektleri çalışma sırasında sentezlenir.
