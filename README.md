<div align="center" dir="rtl">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/header-dark.png">
  <img alt="ضبط" width="420" src="images/header-light.png">
</picture>

### يضبط العربية على لينكس: يفحص ويصلح ويضيف ما ينقص

<p align="center" dir="rtl">
<a href="https://github.com/bilarabiya/dabt/commits/main"><picture><source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/bilarabiya/.github/main/badges/dabt/version-dark.svg"><img alt="الإصدار" src="https://raw.githubusercontent.com/bilarabiya/.github/main/badges/dabt/version-light.svg"></picture></a>
<a href="https://github.com/bilarabiya/dabt/actions/workflows/test.yml"><picture><source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/bilarabiya/.github/main/badges/dabt/tests-dark.svg"><img alt="الاختبارات" src="https://raw.githubusercontent.com/bilarabiya/.github/main/badges/dabt/tests-light.svg"></picture></a>
<a href="https://github.com/bilarabiya/dabt/blob/main/LICENSE"><picture><source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/bilarabiya/.github/main/badges/dabt/license-dark.svg"><img alt="الرخصة" src="https://raw.githubusercontent.com/bilarabiya/.github/main/badges/dabt/license-light.svg"></picture></a>
<a href="https://aur.archlinux.org/packages/dabt-git"><picture><source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/bilarabiya/.github/main/badges/dabt/aur-dark.svg"><img alt="AUR" src="https://raw.githubusercontent.com/bilarabiya/.github/main/badges/dabt/aur-light.svg"></picture></a>
<a href="https://bilarabiya.github.io/projects/dabt/"><picture><source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/bilarabiya/.github/main/badges/dabt/page-dark.svg"><img alt="الشرح في الموقع" src="https://raw.githubusercontent.com/bilarabiya/.github/main/badges/dabt/page-light.svg"></picture></a>
</p>

</div>

<div dir="rtl">

معظم برامج لينكس تستطيع عرض العربية، لكن الإعدادات من حولها متروكة للصدفة: خط غريب مع أن عندك أجمل منه، وأسماء ملفات تظهر أرقاما. يجد ضبطٌ ما يحتاج إلى إصلاح، ويقوله بالعربية، ويصلحه إن وافقت. ويضيف بأمر واحد ما صنعناه في بالعربية: طرفية تعرض العربية، وتدقيق الإملاء، والبحث الذي يجد الكلمة كيفما كُتبت، والنص السليم من ملفات PDF، وقارئ يبحث فيها بالعربية.

</div>

<div dir="rtl">

## الفرق

### طرفية لا تعرض العربية

حروف مقطّعة ومعكوسة. يسألك ضبطٌ أولا هل تراها سليمة، فإن قلت لا كتَب بالإنجليزية، وفتح لك التقرير بالعربية في المتصفح، وعرَض أن يضيف طرفية تعرضها، بجانب طرفيتك.

</div>

<p align="center"><img alt="طرفية تعكس العربية، فيفتح ضبطٌ تقريره في المتصفح ويضيف طرفية تعرضها متصلة ومرتّبة" src="images/demo.gif"></p>

<div dir="rtl">

### أسماء ملفات تظهر أرقاما

يصلحها `dabt fix` مع الخطوط، ويسألك قبل كل تغيير.

</div>

<p align="center"><img alt="أسماء الملفات العربية أرقام، وبعد dabt fix تظهر كما هي" src="images/fix.gif"></p>

<div dir="rtl">

### لا تدقيق للإملاء

في الجملتين ثلاثة أخطاء، ولايبر أوفيس لا يرى منها شيئا:

</div>

<p align="center"><img alt="ثلاثة أخطاء في لايبر أوفيس دون أي خط تحتها" src="images/spelling-before.png"></p>

<div dir="rtl">

بعد `dabt add spelling sentence`:

</div>

<p align="center"><img alt="الأخطاء الثلاثة نفسها وتحت كل منها خط أحمر" src="images/spelling-after.png"></p>

<div dir="rtl">

### نص مكسور من ملف PDF

كلمات مقطّعة لا يجدها البحث. بعد `dabt add pdf` يخرج النص سليما.

</div>

<p align="center"><img alt="نص مقطع من ملف PDF، وبعد إضافة نسخٍ يخرج سليما" src="images/pdf.gif"></p>

<div dir="rtl">

## التثبيت

يحتاج إلى بايثون 3.9 أو أحدث، ويثبته [pipx](https://pipx.pypa.io). ابدأ بالسطر الذي يناسب نظامك.

أوبنتو ودبيان:

</div>

```sh
sudo apt install pipx git
```

<div dir="rtl">

فيدورا:

</div>

```sh
sudo dnf install pipx git
```

<div dir="rtl">

آرتش:

</div>

```sh
sudo pacman -S python-pipx git
```

<div dir="rtl">

ثم على أي نظام:

</div>

```sh
pipx ensurepath
pipx install git+https://github.com/bilarabiya/dabt
```

<div dir="rtl">

افتح نافذة طرفية جديدة واكتب `dabt`.

أو جرّبه دون تثبيت:

</div>

```sh
git clone https://github.com/bilarabiya/dabt
cd dabt
python3 -m dabt
```

<div dir="rtl">

## الاستعمال

1. `dabt` يفحص ولا يغير شيئا. يسألك أول مرة هل تعرض طرفيتك العربية سليمة ويتذكر جوابك، و `dabt --ask` يسألك من جديد.
2. `dabt fix` يصلح، ويسألك قبل كل تغيير.
3. `dabt add` يعرض ما يمكن إضافته، ويسألك عن كل واحد.
4. `dabt remove` يزيل ما أضفته، و `dabt update` يحدثه ويحدّث ضبطا نفسه.
5. `dabt undo` يعيد كل شيء كما كان.

## ما يفحصه

1. **الخطوط**: أي خط يرسم العربية فعلا في النص العادي ونص القراءة والخط الثابت، وفي البرامج التي تطلب خطّا عربيا بعينه. وإن لم يكن عندك خط ثابت العرض فيه العربية أنزل لك DejaVu Sans Mono، دون كلمة سر المدير.
2. **git**: هل تظهر أسماء الملفات العربية كما هي.
3. **لوحة المفاتيح**: هل فيها العربية، وهل يكتب مفتاح «لا» حرفين. يخبرك فقط.
4. **الطرفية**: هل تصل الحروف وترتبها. ويعرض أن يضيف طرفية تفعل ذلك.

## ما يضيفه

1. **إملاء** <code dir="ltr">dabt add spelling</code>: يدقق [الإملاء العربي](https://github.com/bilarabiya/imla) في لايبر أوفيس وفيرفكس وبرامج كيدي وجنوم وفيم ونيوفيم. ويجعل لايبر أوفيس يَعُدّ النص العربي عربيا، فهو يَعُدّه هنديا على نظام إنجليزي.
2. **سياق** <code dir="ltr">dabt add sentence</code>: يجد [الكلمة الصحيحة في غير مكانها](https://github.com/bilarabiya/siyaq)، في لايبر أوفيس.
3. **قياس** <code dir="ltr">dabt add word</code>: خطوط تعرض [ملفات وورد العربية بحجمها](https://github.com/bilarabiya/qiyas) في لايبر أوفيس وأونلي أوفيس، مكان الخطوط التي تنقص لينكس.
4. **نسخ** <code dir="ltr">dabt add pdf</code>: يستخرج [النص العربي السليم](https://github.com/bilarabiya/naskh) من ملفات PDF.
5. **كشف** <code dir="ltr">dabt add scan</code>: يجعل [الكتب العربية المصورة](https://github.com/bilarabiya/kashf) قابلة للبحث والنسخ.
6. **قارئ** <code dir="ltr">dabt add reader</code>: يجعل Papers قارئ غنوم، و Okular قارئ كدي، و zathura [تجد](https://github.com/bilarabiya/poppler-arabic) الكلمة العربية في ملفات PDF وتنسخها سليمة. يعمل على آرتش وفيدورا ودبيان 13 وأوبنتو 24.04.
7. **طرفية** <code dir="ltr">dabt add terminal</code>: [طرفية تعرض العربية](https://github.com/bilarabiya/st-arabic) متصلة ومرتّبة، بجانب طرفيتك لا مكانها، ومعها خط كوكب مونو إن لم يكن عندك. لأجهزة إنتل و AMD ذات 64 بت، ولأنظمة صدرت منذ 2022 تقريبا.
8. **يُسر** <code dir="ltr">dabt add search</code>: [يبحث في ملفاتك](https://github.com/bilarabiya/yusr) فيجد الكلمة كيفما كُتبت، في الطرفية، وفي نيوفيم 0.9 أو أحدث.
9. **قائمة** <code dir="ltr">dabt add menu</code>: [dmenu تعرض العربية وتجدها](https://github.com/bilarabiya/dmenu-arabic)، بجانب dmenu التي عندك.
10. **قطف** <code dir="ltr">dabt add fzf</code>: [نسخة من fzf تجد السطر العربي كيفما كُتب](https://github.com/bilarabiya/qatf)، بالأمر `qatf` بجانب fzf التي عندك.

لا يعرض ضبطٌ القارئَ والقائمة وقطف إلا على مَن يستعمل Papers أو Okular أو zathura، و dmenu، و fzf. ونسخ وكشف والقارئ ويُسر والقائمة وقطف لأجهزة إنتل و AMD ذات 64 بت.

## ما يعدك به

1. لا يتغير شكل الإنجليزية. يقارن الخطوط قبل الإصلاح وبعده، ويتراجع إن تغير شيء منها.
2. لا يعدل ملف خطوط كتبته بنفسك، بل يضع قاعدته في ملف وحدها.
3. لا يطلب كلمة سر المدير. إن نقصك خط كُتُب لك أمر تثبيته.
4. لا يتصل بالشبكة إلا حين تضيف شيئا أو تحدثه أو توافق على إنزال خط، ولا يرسل عنك شيئا. يُنزّل من صفحات بالعربية وصفحة خط DejaVu على GitHub، ويرفض كل ملف لا يطابق بصمته المعروفة.
5. لا يضع ملفا مكان ملف عندك.

## إن كان عندك إصدار أقدم من 0.6

لم تكن الإصدارات القديمة تعرف أنها قديمة. حدثها مرة واحدة بالأمر `pipx upgrade dabt`، وبعدها يكفي `dabt update`.

## حدود معروفة

1. جُرّب على آرتش ودبيان وفيدورا. وعلى غيرها يعمل الفحص، لكنه لا يعرف أمر تثبيت الخطوط.
2. إن كانت لك قاعدة خطوط خاصة فقد تغلب قاعدته، فيدلك على ملفك ويتركه كما هو.
3. لا يضيف شيئا إلى لايبر أوفيس أو فيرفكس المثبتين من Flatpak أو Snap.
4. في فيدورا تترك الطرفية المضافة مكان الرموز التعبيرية الملونة فارغا.
5. البرامج التي ترسم العربية بنفسها تحتاج إلى إصلاح فيها، وضبطٌ لا يصلحها.
6. القارئ المضاف يستعمل poppler الذي في مكتبتنا، فتصله إصلاحاته الأمنية مع `dabt update` لا مع تحديث النظام.
7. لا يرى لوحة المفاتيح في بعض بيئات Wayland، ولا يفحص مفتاح «لا» فيها.
8. إن كان في نظامك قاموس عربي فإن كيت وبرامج كيدي تقدمه على إملاء، وهو أقدم. أما لايبر أوفيس وفيرفكس ومحرر جنوم فتستعمل إملاء.

## أضف فحصا

كل فحص ملف صغير في `dabt/checks`. ويشغل `python3 -m unittest discover -s tests` الاختبارات في مجلدات مؤقتة لا تمس إعداداتك.

</div>

<br>

<div align="center" dir="rtl">

جزء من [بالعربية](https://github.com/bilarabiya) · رخصة MIT

</div>
