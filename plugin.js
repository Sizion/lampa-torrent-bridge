(function () {
    'use strict';
    var endpoint = '__BRIDGE_URL__';
    if (endpoint.indexOf('http://') !== 0 || window.lampaTorrentBridge === endpoint) return;
    window.lampaTorrentBridge = endpoint;
    var busy = false;

    function notify(message) {
        Lampa.Noty.show(message);
    }

    function send(item) {
        if (busy) return notify('Отправка уже идёт');
        var link = item.MagnetUri || item.Link || '';
        if (!link && /^[a-f0-9]{40}$/i.test(item.InfoHash || ''))
            link = 'magnet:?xt=urn:btih:' + item.InfoHash;
        if (!link) return notify('Парсер не вернул ссылку на раздачу');
        var request = new XMLHttpRequest();
        function finish(message) {
            busy = false;
            notify(message);
        }
        try {
            request.open('POST', endpoint, true);
            request.timeout = 8000;
            request.onload = function () {
                finish({
                    202: 'Передано в qBittorrent',
                    403: 'Обновите ссылку плагина на ТВ',
                    422: 'Нужен magnet или ссылка разрешённого парсера',
                    503: 'Проверьте путь к qBittorrent на ПК'
                }[request.status] || 'ПК не принял раздачу');
            };
            request.onerror = request.ontimeout = function () {
                finish('Нет ответа от ПК. Проверьте сеть и Start.cmd');
            };
            busy = true;
            request.send(link);
        } catch (error) {
            finish('Lampa не смогла подключиться к ПК');
        }
    }

    Lampa.Listener.follow('torrent', function (event) {
        if (window.lampaTorrentBridge !== endpoint || event.type !== 'onlong' ||
            !event.menu || !event.element) return;
        var controller = Lampa.Controller.enabled().name;
        event.menu.push({
            title: 'Отправить на ПК',
            subtitle: 'qBittorrent',
            onSelect: function () {
                Lampa.Controller.toggle(controller);
                send(event.element);
            }
        });
    });
})();
