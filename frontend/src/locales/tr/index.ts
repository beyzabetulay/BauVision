import { eventMessages } from '../events';
import type de from '../de';

const tr: typeof de = {
  events: eventMessages.tr,
  app: { name: 'Baufortschritt', subtitle: 'Proje çalışma alanı', workspace: 'Çalışma alanı', navigation: 'Ana gezinme', language: 'Dil', skip: 'İçeriğe geç', today: 'Bugün', demo: 'Demo ortamı', demoNotice: 'Sentetik proje seçimi. Bağlanan sentetik analizler şantiye günlüğünde görünür.', security: 'Yerel geliştirme · Oturum açma henüz kullanılamıyor', notFound: 'Sayfa bulunamadı', back: 'Panoya dön' },
  nav: { journal: 'Şantiye günlüğü', dashboard: 'Pano', projects: 'Projeler', cameras: 'Kameralar', import: 'Veri içe aktarma', processing: 'İşleme', archive: 'Görüntü arşivi', comparison: 'Görüntü karşılaştırma', quality: 'Veri kalitesi', schedule: 'İş programı', reports: 'Raporlar', settings: 'Ayarlar' },
  descriptions: {
    journal: 'Kamera gözlemlerini ve kanıtlı inşaat olaylarını inceleyin.',
    dashboard: 'Projelere genel bakış. Önce güvenilir veriler.',
    projects: 'İnşaat projelerini yönetin ve çalışma alanını seçin.',
    cameras: 'Kameraları ve yapılandırma profillerini yönetin.',
    import: 'Videoları ve görüntü arşivlerini izlenebilir kaynak bilgileriyle içe aktarın.',
    processing: 'İşleri, ilerlemeyi, hataları ve iptalleri takip edin.',
    archive: 'Kaydedilmiş ve doğrulanmış görüntüleri tarih ve saate göre inceleyin.',
    comparison: 'İki bağımsız takvim günü ve mevcut çekim saatlerini karşılaştırın.',
    quality: 'Eksik görüntüleri ve belirsiz zaman damgalarını inceleyin.',
    schedule: 'Planlanan tarihleri kanıtlanmış gözlemlerle karşılaştırın.',
    reports: 'İzlenebilir raporlar ve onaylı dışa aktarımlar oluşturun.',
    settings: 'Çalışma alanının dilini ve görünümünü seçin.',
  },
  common: { planned: 'Planlandı', unavailable: 'Henüz kullanılamıyor', plannedDetail: 'Bu işlev planlanmıştır. Bu temelde veri işlenmez veya sonuç üretilmez.', loading: 'Örnek seçimler yükleniyor …', error: 'Yerel API erişilemiyor veya geçersiz veri döndürdü.', retry: 'Yeniden dene', empty: 'Örnek proje bulunmuyor.', chooseProject: 'Proje seçin', chooseCamera: 'Kamera seçin', project: 'Seçilen inşaat projesi', camera: 'Seçilen kamera', noProject: 'Proje seçilmedi', noCamera: 'Kamera seçilmedi', timezone: 'Kamera saat dilimi', connected: 'Yerel API bağlı', offline: 'Yerel API kullanılamıyor', checking: 'Bağlantı kontrol ediliyor', synthetic: 'Sentetik seçim', noData: 'Veri yok', notEvaluated: 'Değerlendirilmedi', noJobs: 'İşleme henüz uygulanmadı', languageHint: 'Dil tercihi bu cihazda saklanır.', storageHint: 'Dil tercihi kaydedilemedi. Bu oturum için geçerlidir.' },
  dashboard: { selection: 'Çalışma alanını seçin', selectionHint: 'Bu seçim projelerin ve kameraların ayrılığını gösterir.', images: 'Mevcut görüntüler', imagesHint: 'Henüz bir görüntü veri kümesi bağlanmadı.', coverage: 'Veri kümesi kapsamı', coverageHint: 'Doğrulanmış görüntüler olmadan kapsam bilinmez.', processing: 'İşleme durumu', processingHint: 'İşler sonraki bir adımda eklenecek.', progress: 'İnşaat ilerlemesi', progressHint: 'Doğrulanmış gözlemler olmadan ilerleme gösterilmez.', deviation: 'Program sapması', deviationHint: 'Henüz bir iş programı bağlanmadı.', next: 'Sonraki geliştirme adımı', nextTitle: 'Kamera görüntülerinden kanıtlı inşaat olayları', nextDetail: 'Şantiye günlüğü ve günlük gözlenen zaman çizelgesi yerel analizleri kullanır. Diğer algılayıcılar bağımsız değerlendirmeden sonra gelir.', comparisonHint: 'Varsayılan referans: 12:00. Eksik görüntüler görünür kalır; alternatifler açıkça seçilir.' },
  demoLabels: { projectOne: 'Örnek proje A', projectTwo: 'Örnek proje B', cameraOne: 'Örnek kamera 1', cameraTwo: 'Örnek kamera 2' },
  appearance: {
    title: 'Görünüm', light: 'Açık', dark: 'Koyu', system: 'Sistem',
    switchToDark: 'Koyu temayı etkinleştir', switchToLight: 'Açık temayı etkinleştir',
    hint: 'Görünüm bu cihazda saklanır. Sistem seçeneği tarayıcı veya işletim sistemi tercihini izler.',
    resolved: 'Geçerli tema', storageHint: 'Görünüm tercihi kaydedilemedi. Bu oturum için geçerlidir.',
  },
  comparison: {
    dateHint: 'Tarih alanları tarayıcının görünümünü izler. Seçilen tarihler ayrıca uygulama dilinde gösterilir.',
    sideA: 'Görüntü A', sideB: 'Görüntü B', dateA: 'Tarih A', dateB: 'Tarih B',
    hourA: 'Çekim saati A', hourB: 'Çekim saati B', selectedDate: 'Seçilen tarih',
    selectedHour: 'Seçilen referans saati', noDate: 'Tarih seçilmedi',
    placeholderA: 'Boş görüntü yer tutucusu A', placeholderB: 'Boş görüntü yer tutucusu B',
    noImage: 'Görüntü yok', unavailable: 'Veri kümesi bağlı değil. Görüntü alınmıyor.',
    hoursHint: 'Seçilebilir saatler referans saatleridir. Gerçek görüntü kullanılabilirliği doğrulanmamıştır.',
    range: 'Seçilen tarih aralığı', rangePrompt: 'Seçilen aralığı görmek için iki tarih seçin.',
    calendarDays: 'Takvim günü sayısı', datasetRange: 'Mevcut veri kümesinin tarih aralığı: bilinmiyor – veri kümesi bağlı değil.',
  },
};

export default tr;
