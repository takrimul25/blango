# DRF Filtering — ধাপে ধাপে বাংলায় ব্যাখ্যা

এই নোটটি Coursera/Codio কোর্সের **"Filtering"** লেসনের সহজ বাংলা ব্যাখ্যা। সব কোড `blog/api/views.py` আর `blog/api/urls.py` ফাইলে যাবে।

---

## এই লেসনে কী শিখব

1. **Queryset ফিল্টার** করলে আসলে কী হয়।
2. তিন ধরনের ফিল্টারিং:
   - **User-based filtering**: কে request করছে (লগইন করা কি না, admin কি না), তার উপর নির্ভর করে ডাটা দেখানো।
   - **URL-based filtering**: URL-এর **path**-এর ভেতরের মান দিয়ে ফিল্টার, যেমন `/posts/by-time/today/`।
   - **Query parameter filtering**: URL-এর `?` এর পরের মান দিয়ে ফিল্টার, যেমন `/posts/?author=1`।
3. Blango-তে user-based আর URL-based filtering যোগ করা।

---

## ধাপ ০: Repo clone করা (শুধু Codio-তে)

নতুন Codio অ্যাসাইনমেন্টে তোমার কোড থাকে না, তাই GitHub থেকে clone করতে হয়:

```bash
git clone git@github.com:<your_github_username>/blango.git
```

যদি `blango` ফোল্ডার আগে থেকেই থাকে, তাহলে শুধু সর্বশেষ কোড আনো:

```bash
cd blango
git pull
```

---

## ধাপ ১: Queryset কী, আর `get_queryset()` কেন লাগে

**Queryset** হলো database-এর কাছে একটা প্রশ্ন: "কোন কোন row আমাকে দাও?"। যেমন `Post.objects.all()` মানে "সব Post দাও"।

এখন পর্যন্ত আমাদের `PostViewSet`-এ লেখা ছিল:

```python
queryset = Post.objects.all()
```

এটা একটা **static** (স্থির) queryset। যে-ই request করুক (admin, সাধারণ user, বা লগইন না করা কেউ), সবাই একই ডাটা পায়।

কিন্তু আমরা চাই **প্রতিটি request অনুযায়ী আলাদা ডাটা** দেখাতে। এর জন্য DRF-এ `get_queryset()` মেথড আছে:

- এই মেথড **প্রতিটি request-এ নতুন করে চলে**।
- ডিফল্টভাবে এটা শুধু `self.queryset` ফেরত দেয়।
- আমরা এটা override করে (নিজের মতো লিখে) ফিল্টার যোগ করতে পারি।
- এর ভেতরে `self.request` (কে request করছে) আর `self.kwargs` (URL-এর মান) ব্যবহার করা যায়।

---

## ধাপ ২: User-based filtering

### নিয়মগুলো

| কে request করছে | কী দেখবে |
|---|---|
| **Admin/Staff** user | **সব** Post (published + unpublished) |
| সাধারণ **লগইন করা** user | Published Post **অথবা** নিজের লেখা Post |
| **লগইন না করা** (anonymous) user | **শুধু published** Post |

"Published" মানে যে Post-এর `published_at` তারিখ **এখনকার সময় বা তার আগের**। যে Post-এর `published_at` খালি বা ভবিষ্যতের, সেটা এখনো unpublished।

### প্রথমে imports যোগ করো (`blog/api/views.py`-এর উপরে)

```python
from django.db.models import Q
from django.utils import timezone
```

- `timezone.now()`: এখনকার সময় দেয়।
- `Q`: দুইটা শর্তকে **OR** (`|`) দিয়ে জোড়া লাগাতে কাজে লাগে।

### `PostViewSet`-এ `get_queryset()` যোগ করো

```python
class PostViewSet(viewsets.ModelViewSet):
    permission_classes = [AuthorModifyOrReadOnly | IsAdminUserForObject]
    queryset = Post.objects.all()   # get_queryset() এর ভেতরে এটাই ব্যবহার করব

    def get_queryset(self):
        if self.request.user.is_anonymous:
            # লগইন করা নেই → শুধু published
            return self.queryset.filter(published_at__lte=timezone.now())

        if self.request.user.is_staff:
            # admin/staff → সব Post
            return self.queryset

        # সাধারণ লগইন user → published অথবা নিজের লেখা
        return self.queryset.filter(
            Q(published_at__lte=timezone.now()) | Q(author=self.request.user)
        )
```

### লাইন ধরে ধরে ব্যাখ্যা

- `self.request.user.is_anonymous`: user লগইন না করলে `True`।
- `published_at__lte=timezone.now()`: `__lte` মানে **less than or equal** (≤)। অর্থাৎ "যাদের `published_at` এখনকার সময়ের সমান বা আগে"।
- `self.request.user.is_staff`: Django admin-এ ঢুকতে পারে এমন user হলে `True`।
- `Q(...) | Q(...)`: "**এটা অথবা ওটা**"। Published হলে দেখাও, **অথবা** author যদি আমি নিজে হই তাহলেও দেখাও।

### ⚠️ কোর্সের কোডে একটা ভুল আছে

কোর্সের PDF-এ লেখা আছে:

```python
if not self.request.user.is_staff:
    # allow all
    return self.queryset
```

এখানে `not` থাকার কারণে **সাধারণ user সব Post দেখে ফেলে** (unpublished সহ), আর **admin শুধু published + নিজের Post দেখে**। এটা লেসনের নিয়মের ঠিক উল্টো। তাই উপরের কোডে আমি `if self.request.user.is_staff:` (`not` ছাড়া) লিখেছি, যাতে নিয়ম ঠিকমতো কাজ করে। কোর্সের অটো-চেকার যদি হুবহু কোড চায়, তাহলে কোর্সেরটা লিখতে পারো, কিন্তু সঠিক লজিক হলো উপরেরটা।

---

## ধাপ ৩: `list()`-এর cache-এ `vary_on_headers` যোগ করা

আগের Caching লেসনে আমরা Post list **২ মিনিটের জন্য cache** করেছিলাম:

```python
@method_decorator(cache_page(120))
def list(self, *args, **kwargs):
    return super(PostViewSet, self).list(*args, **kwargs)
```

**সমস্যা:** এখন একেক user একেক রকম list দেখে। Cache যদি user আলাদা না করে, তাহলে:

1. Admin প্রথমে `/api/v1/posts/` খুলল, আর সব Post (unpublished সহ) **cache-এ জমা হলো**।
2. এরপর লগইন না করা কেউ একই URL খুলল, আর cache থেকে **admin-এর list পেয়ে গেল**। এভাবে unpublished Post ফাঁস হয়ে যায়।

**সমাধান:** `vary_on_headers("Authorization", "Cookie")` যোগ করো। এতে Django প্রতিটি আলাদা `Authorization` header (token/basic login) আর `Cookie` (session login) এর জন্য **আলাদা cache** রাখে:

```python
@method_decorator(cache_page(120))
@method_decorator(vary_on_headers("Authorization", "Cookie"))
def list(self, *args, **kwargs):
    return super(PostViewSet, self).list(*args, **kwargs)
```

---

## ধাপ ৪: `retrieve()` (একটা Post দেখা) আপনাআপনি ঠিক হয়ে যায়

`get_queryset()` বদলালে **সব action-এ** (list, retrieve, update, delete, `mine`) এর প্রভাব পড়ে। কারণ DRF একটা Post খোঁজার সময় এভাবে খোঁজে:

```python
self.get_queryset().get(pk=pk)     # এভাবে খোঁজে
# Post.objects.get(pk=pk)          # এভাবে নয়
```

তাই লগইন না করা কেউ যদি একটা unpublished Post-এর URL (`/api/v1/posts/5/`) খোলে, সে **404 Not Found** পাবে। আলাদা কোড লিখতে হয় না।

---

## ধাপ ৫: URL-based filtering

### Path parameter আর Query parameter-এর পার্থক্য

| ধরন | উদাহরণ | কোথায় পাওয়া যায় |
|---|---|---|
| **Path parameter** (এই লেসন) | `/api/v1/posts/by-time/today/` | `self.kwargs` |
| **Query parameter** (পরের মডিউল) | `/api/v1/posts/?period=today` | `self.request.query_params` |

### আমরা কী বানাব

| URL | কী দেখাবে |
|---|---|
| `/api/v1/posts/by-time/new/` | গত **১ ঘণ্টায়** published Post |
| `/api/v1/posts/by-time/today/` | **আজকে** published Post |
| `/api/v1/posts/by-time/week/` | গত **৭ দিনে** published Post |
| অন্য কিছু, যেমন `/by-time/abc/` | **404** error |

### নতুন imports যোগ করো

```python
from datetime import timedelta
from django.http import Http404
```

- `timedelta(hours=1)`: "১ ঘণ্টা" সময়ের পরিমাণ। `timezone.now() - timedelta(hours=1)` মানে "১ ঘণ্টা আগে"।
- `Http404`: "পাওয়া যায়নি" error ফেরত দেয়।

### সম্পূর্ণ `get_queryset()` (user + URL filtering একসাথে)

লক্ষ্য করো: আগে আমরা user অনুযায়ী সাথে সাথে `return` করছিলাম। এখন `return` না করে ফলাফল একটা `queryset` **ভেরিয়েবলে রাখি**, তারপর সেটার উপর সময়ের ফিল্টার লাগাই।

```python
    def get_queryset(self):
        # ১) user অনুযায়ী ফিল্টার
        if self.request.user.is_anonymous:
            # শুধু published
            queryset = self.queryset.filter(published_at__lte=timezone.now())
        elif self.request.user.is_staff:
            # admin/staff → সব
            queryset = self.queryset
        else:
            # published অথবা নিজের লেখা
            queryset = self.queryset.filter(
                Q(published_at__lte=timezone.now()) | Q(author=self.request.user)
            )

        # ২) URL থেকে period_name নেওয়া
        time_period_name = self.kwargs.get("period_name")

        if not time_period_name:
            # সাধারণ /posts/ URL → আর কোনো ফিল্টার লাগবে না
            return queryset

        # ৩) সময় অনুযায়ী ফিল্টার
        if time_period_name == "new":
            return queryset.filter(
                published_at__gte=timezone.now() - timedelta(hours=1)
            )
        elif time_period_name == "today":
            return queryset.filter(
                published_at__date=timezone.now().date(),
            )
        elif time_period_name == "week":
            return queryset.filter(
                published_at__gte=timezone.now() - timedelta(days=7)
            )
        else:
            raise Http404(
                f"Time period {time_period_name} is not valid, should be "
                f"'new', 'today' or 'week'"
            )
```

> ⚠️ কোর্সের এই অংশেও একই ভুল আছে: `elif not self.request.user.is_staff:`। উপরে `not` ছাড়া ঠিক করে লেখা হয়েছে।

### নতুন lookup-গুলোর মানে

- `self.kwargs.get("period_name")`: URL-এর `<str:period_name>` অংশের মান। সাধারণ `/posts/` URL-এ এটা থাকে না, তাই `None` আসে।
- `published_at__gte=...`: `__gte` মানে **greater than or equal** (≥), অর্থাৎ "এই সময়ের পরে বা সমান"।
- `published_at__date=timezone.now().date()`: শুধু **তারিখ** মিলাও (সময় বাদ দিয়ে), অর্থাৎ "আজকের তারিখ"।

---

## ধাপ ৬: URL pattern যোগ করা (`blog/api/urls.py`)

Router নিজে থেকে `by-time` URL বানায় না, তাই হাতে একটা pattern যোগ করতে হয়:

```python
    path("", include(router.urls)),
    path(
        "posts/by-time/<str:period_name>/",
        PostViewSet.as_view({"get": "list"}),
        name="posts-by-time",
    ),
```

- `<str:period_name>`: URL-এর এই অংশটা `period_name` নামে `self.kwargs`-এ যায়।
- `PostViewSet.as_view({"get": "list"})`: এই URL-এ **GET** request এলে viewset-এর **`list()`** মেথড চলবে। সাধারণ Post list-ও একই `list()` চালায়। পার্থক্য শুধু এটুকু যে এখানে `period_name` পাওয়া যায়।
- লেসন বলেছে এটা `path("", include(router.urls)),` এর **পরে** বসাতে।

---

## ধাপ ৭: পরীক্ষা করে দেখা

1. Server চালাও: `python3 manage.py runserver 0.0.0.0:8000`
2. Browser বা Postman-এ খোলো:
   - `/api/v1/posts/by-time/new/`
   - `/api/v1/posts/by-time/today/`
   - `/api/v1/posts/by-time/week/`
3. ডাটা না দেখালে **Django admin**-এ গিয়ে কিছু Post-এর `published_at` বদলাও (যেমন আজকের তারিখ, বা ভবিষ্যতের তারিখ দিয়ে unpublished বানাও)।
4. User-based filtering দেখতে **২–৩টা আলাদা account** লাগবে: একটা admin, একটা সাধারণ user, আর logout অবস্থা।

**Cache নিয়ে চিন্তা নেই:** Django cache key বানানোর সময় **URL** হিসাবে নেয়। `/posts/` আর `/posts/by-time/today/` আলাদা URL, তাই দুটো একই `list()` চালালেও এদের cache আলাদা থাকে, একটার সাথে আরেকটা মিশে যায় না।

---

## ধাপ ৮: Query parameter filtering (শুধু পরিচয়)

এই লেসনে বিস্তারিত নেই। এক লাইনে: `get_queryset()`-এর ভেতরে query parameter পড়া যায় এভাবে:

```python
self.request.query_params.get("author")   # /posts/?author=1 → "1"
```

পরের মডিউলে **django-filter** প্যাকেজ দিয়ে এটা সহজে করা শিখবে।

---

## ধাপ ৯: GitHub-এ push করা

```bash
git add .
git commit -m "Finish filtering"
git push
```

---

## এক নজরে সারাংশ

| বিষয় | মূল কথা |
|---|---|
| `get_queryset()` | প্রতিটি request-এ চলে, এখানে ফিল্টার লিখি |
| `self.request.user` | কে request করছে |
| `self.kwargs` | URL path-এর মান (যেমন `period_name`) |
| `self.request.query_params` | `?` এর পরের মান |
| `Q(a) \| Q(b)` | a **অথবা** b |
| `__lte` / `__gte` | ≤ / ≥ |
| `__date` | শুধু তারিখ মিলানো |
| `vary_on_headers(...)` | প্রতিটি user-এর জন্য আলাদা cache |
| `Http404` | ভুল period দিলে "পাওয়া যায়নি" |
