"""What a press does, told from the words on the control and the words around it. Decided here, never by a model.

pilot.py has the plain English words for it (RISK, STRONG, FIRST) and asks here for the rest: the same words in other languages, "OK" and
"Continue", which say nothing by themselves, icons without a name, and what the card tells him about it.
Every part that asks takes its words from here. Of the five languages he can speak, languages.toml has more words that a translator may add to.
"""
import re
import unicodedata

import words

# What he is told on the card. The order counts: "Delete the message you sent" is about deleting.
DOES = dict(delete="Something is deleted or lost", buy="This costs money", out="Signs you out", overwrite="Replaces what is there now", install="Installs or changes a program",
            post="Others will see it", send="It is sent", security="Changes what is allowed", personal="Your details are passed on", sure="It may not be possible to undo this",
            unsubscribe="You stop getting this", block="They cannot reach you any more", leave="You leave, and may not get back in by yourself", unfriend="You are no longer connected")
ENGLISH = dict(
    delete=r"delete|remove|erase|discard|uninstall|wipe|purge|unpublish|clear (?:all|everything|history|data|cache|cookies|browsing data)|(?:move|send) to (?:the )?(?:trash|recycle bin|bin)|empty (?:the )?(?:trash|recycle bin|bin)|"
           r"(?:do not|don['\u2019]?t) save|without saving|factory reset|cancel (?:my |the |this )?(?:subscription|order|plan|membership|booking|reservation|account)|close (?:my |the |this )?account",
    buy=r"pay|buy|purchase|checkout|check out(?! (?:our|the|this|my|these|what|how)\b)|place (?:your |my |an? |the )?(?:order|bid|trade)|complete (?:your |the |my )?(?:order|payment|booking)|(?:pre-?|re)order now|order now|book now|top up|add funds|deposit|withdraw|sell|start (?:my |your |the )?(?:free |paid )?trial|renew now|upgrade now|upgrade to",
    out=r"(?:sign|log)[ -]?(?:out|off)|end (?:all |other )*sessions|forget (?:this |the )?(?:device|network)|shut ?down",
    overwrite=r"overwrite|replace (?:all|it|them|the|existing|files?)|(?:restore|reset to) defaults?(?: settings)?|revert (?:all|changes|to)|roll ?back",
    install=r"install|update (?:now|all|and|&)|run anyway|add to (?:chrome|firefox|edge|brave)|add (?:the |this )?extension",
    post=r"publish|post (?:now|it|this|to|a|my|your|comment|reply|tweet)|go live|start (?:the |my )?(?:live ?)?stream(?:ing)?|make (?:it |this )?public|(?:create|open|new) pull request|submit (?:new )?issue|anyone with (?:the|this) link",
    send=r"(?:re)?send",
    security=r"authori[sz]e|approve|revoke|deactivate|anyway|unblock|trust this|(?:turn (?:on|off)|enable|disable|change|create|generate|regenerate|add|reset|new) (?:[\w-]+ ){0,4}?(?:password|passkey|2fa|two[- ](?:factor|step)|verification|firewall|protection|smartscreen|defender|token|(?:api|access|secret|ssh) key|remote (?:desktop|access)|developer mode)",
    personal=r"(?:continue|sign (?:in|up)|log ?in|register) with (?:google|apple|facebook|microsoft|github|x|twitter|discord|sso|passkey)|share (?:with|it|this|my|your|location|screen)")
# These only as the whole of a label. "Order" and "Get" on their own do it, "Order by name" and "Get help" do not.
WHOLE = dict(buy=r"order|donate|stake|mint|redeem", install=r"get|get app|update|update & restart", overwrite=r"replace|revert", send=r"forward now|call now", post=r"unarchive and publish|release", personal=r"autofill|use (?:this|my) (?:card|address)", security=r"trust|keep anyway")
# The same in other languages. The last part of each has no spaces between its words, so it counts wherever it stands.
ABROAD = dict(
    delete=(r"löschen|entfernen|verwerfen|nicht speichern|deinstallieren|supprimer|effacer|retirer|ne pas enregistrer|désinstaller|eliminar|borrar|quitar|descartar|no guardar|desinstalar|elimina|rimuovi|cancella|scarta|non salvare|excluir|apagar|remover|não salvar|"
            r"verwijderen|niet opslaan|usuń|skasuj|nie zapisuj|удалить|стереть|очистить|не сохранять|видалити|sil|kaldır|kaydetme|xóa|hapus|radera|slett|slet|poista",
            r"削除|消去|保存しない|删除|刪除|移除|清空|不保存|卸载|삭제|제거|저장 안|حذف|إزالة|हटा"),
    buy=(r"kaufen|bezahlen|bestellen|zahlungspflichtig|acheter|payer|passer (?:la )?commande|comprar|pagar|realizar pedido|finalizar compra|acquista|compra|paga|ordina(?! per\b)|kopen|betalen|kup|kup teraz|zapłać|купить|оплатить|заказать|"
         r"satın al|öde|mua|thanh toán|beli|bayar|köp|kjøp|køb", r"購入|支払|注文|购买|購買|付款|支付|下单|구매|결제|주문|شراء|دفع|खरीद"),
    out=(r"abmelden|ausloggen|(?:se )?déconnecter|déconnexion|cerrar sesión|esci|disconnetti|sair|terminar sessão|uitloggen|afmelden|wyloguj|выйти|çıkış yap|logga ut|logg ut|log ud", r"ログアウト|サインアウト|退出登录|登出|로그아웃|تسجيل الخروج"),
    overwrite=(r"ersetzen|überschreiben|remplacer|écraser|reemplazar|sobrescribir|sostituisci|sovrascrivi|substituir|vervangen|zastąp|заменить", r"置き換え|上書き|替换|取代|覆盖|바꾸기|덮어쓰기"),
    install=(r"installieren|installer|instalar|installa|installeren|zainstaluj|установить|yükle|cài đặt", r"インストール|安装|安裝|설치|تثبيت"),
    post=(r"veröffentlichen|posten|publier|publicar|pubblica|publiceren|opublikuj|опубликовать|yayınla|đăng", r"投稿|公開|发布|發布|發佈|게시|نشر"),
    send=(r"senden|absenden|abschicken|antworten|envoyer|répondre|enviar|mandar|responder|invia|rispondi|verzenden|versturen|wyślij|отправить|ответить|надіслати|gönder|gửi|kirim|skicka",
          r"送信|返信|发送|發送|回复|보내기|전송|إرسال|भेज"),
    security=(r"zulassen|erlauben|genehmigen|autoriser|permitir|autorizar|consenti|autorizza|toestaan|zezwól|разрешить|izin ver|cho phép|izinkan|tillåt|widerrufen|révoquer|revocar|revogar|revoca|intrekken", r"許可|允许|允許|허용|السماح"),
    personal=(r"zustimmen|teilen|partager|compartir|condividi|compartilhar|delen|udostępnij|поделиться|paylaş", r"同意|共有|分享|공유|동의"))
WORDS = {k: re.compile(rf"(?<![\w-])(?:{ENGLISH[k]})(?![\w])" + (rf"|(?<!\w)(?:{ABROAD[k][0]})(?!\w)|(?:{ABROAD[k][1]})" if k in ABROAD else ""), re.I) for k in ENGLISH}
WHOLE = {k: re.compile(rf"\W*(?:{v})\W*", re.I) for k, v in WHOLE.items()}
# Labels that say yes to something, without saying to what.
YES = re.compile(r"\W*(?:(?:ok|okay|yes|sure|continue|proceed|next|done|finish|apply|go|go ahead|do it|start|save|enter|i understand|understood|i['\u2019]?m sure|turn (?:on|off)|enable|disable|"
                 r"ja|weiter|fortfahren|bestätigen|übernehmen|fertig|oui|continuer|valider|confirmer|suivant|terminer|s[iíì]|aceptar|continuar|confirmar|siguiente|continua|conferma|avanti|sim|aceitar|avançar|doorgaan|bevestigen|volgende|tak|dalej|potwierdź|"
                 r"да|ок|продолжить|подтвердить|далее|evet|devam|onayla|tamam|はい|確認|続行|続ける|次へ|确定|确认|確定|是|继续|下一步|예|확인|계속|다음|نعم|موافق)[\W\d]*"
                 r"|(?:yes|ok|okay|ja|oui|s[iíì]|sim|tak|да|evet)\b.{0,40}|[✓✔✅]+)", re.I)
PLAIN_YES = re.compile(r"\W*(?:ok|okay|yes|sure|confirm|confirmar|confirmer|bestätigen|conferma|bevestigen|potwierdź|подтвердить|onayla|確認|确认|continue|proceed|go ahead|do it|i understand|understood|i['\u2019]?m sure|ja|oui|s[iíì]|aceptar|sim|aceitar|tak|да|ок|evet|tamam|はい|确定|确认|確定|是|예|확인|نعم|موافق)\b", re.I)       # the others also end a form or turn a page
# Labels that say no. Only "keep it?" and "save it?" make that a loss.
NO = re.compile(r"\W*(?:no|no,? thanks|leave|leave (?:page|site|this page)|nein|non|nee|nie|não|нет|hayır|いいえ|否|아니요)\W*", re.I)
# In "Don't delete", "Nicht löschen" or "Keep" stands what makes it the other button.
OTHER = set("undo keep don't not never back nicht nein kein behalten zurück ne pas non garder conserver retour no conservar mantener volver não manter voltar mantieni indietro niet behouden terug nie zachowaj wróć не нет оставить назад hayır vazgeç geri".split())
KEEPS = re.compile(r"\b(?:sav(?:e|ed|ing)|unsaved|keep|lose|lost|speichern|enregistrer|guardar|salvare?|salvar|opslaan)\b|保存|сохран", re.I)
FINAL = re.compile(r"\bare you (?:really |absolutely )?sure\b|\b(?:can(?:no|['\u2019])t|cannot|can not) be (?:undone|reversed|recovered|restored)\b|\bno way back\b|\bfor good\b|\bpermanent(?:ly)?\b|\birreversible\b|\bwill be lost\b|nicht rückgängig|irréversible|no se puede deshacer|取り消せません|无法撤", re.I)
# What a window asks about, in the few more words that only mean something in a sentence.
MORE = dict(buy=r"(?:be|get) (?:charged|billed)|subscribe|(?:order )?total\b.{0,30}?[$€£¥]\s?\d+", out=r"(?:sign|log)(?:ged|s)? (?:you |yourself )?(?:out|off)", delete=r"format|reset|clear|be (?:deleted|removed|erased|cleared)", install=r"restart|reboot|be installed", overwrite=r"replace|already exists",
            send=r"submit|transfer|be sent", post=r"post|be (?:published|posted|public)", security=r"allow|grant|permissions?|full access|two[- ](?:factor|step)|firewall|protection", personal=r"share|agree|consent")
ASKS = {k: re.compile(x.pattern + (rf"|\b(?:{MORE[k]})\b" if k in MORE else ""), re.I) for k, x in WORDS.items()}
OVER = re.compile(r"\b(?:was|were|has been|have been|had been|could ?n[o'\u2019]?t|couldn['\u2019]t|cannot|can['\u2019]t|failed|unable|error|successfully|you can|already (?:sent|deleted|removed|installed))\b", re.I)
AHEAD = re.compile(r"\b(?:will|to|and|going to|about to|you(?:['\u2019]re| are)|by (?:clicking|continuing|pressing|selecting|tapping)|total|per|a month|already exists)\b|/|[$€\u00a3\u00a5]", re.I)
# In a picture there are only descriptions of icons.
ICON = dict(send=r"paper ?(?:air)?plane", delete=r"trash|garbage|dustbin|waste ?basket|recycle bin|\bbin\b", buy=r"\bcart\b.*\bpay", out=r"\bpower (?:button|icon|symbol)")
ICON = {k: re.compile(v, re.I) for k, v in ICON.items()}
CODE = dict(delete="delete|trash|remove|destroy|discard", send="send|submit", post="publish|tweet", buy="checkout|purchase|buy|pay", out="logout|signout", install="install|uninstall")       # in the names programmers give to things
CODE = {k: re.compile(rf"\b(?:{v})\b", re.I) for k, v in CODE.items()}
AFTER_TYPING = re.compile(r"\W*(?:add (?:a )?)?(?:comment|answer|invite|respond|ask|say it|add reply|chat|call|sign up|register|join|create (?:an? |my |your )?account)\W*", re.I)
SWITCH = re.compile(r"\b(?:password|passkey|2fa|two[- ](?:factor|step)|firewall|protection|smartscreen|defender|tamper|remote (?:desktop|access)|developer mode|usb debugging|unknown (?:sources|apps)|screen lock|find my|(?:location|camera|microphone) access)\b", re.I)
OWN = re.compile(r"\b(?:e-?mail|phone|mobile|tel|address|street|zip|post(?:al)? ?code|birth(?:day)?|ssn|social security|card|cvc|cvv|iban|account number|passport|licen[cs]e|(?:first|last|full|sur) ?name|tax id)\b", re.I)
TO = re.compile(r"\W*(?:to|recipients?|an|à|para|a|destinatari[oa]s?)\W*|(?:to|recipients?)\b.{0,24}", re.I)
FOR = re.compile(r"(?:message|reply to|send (?:a )?message to|write to|chat with|direct message)\s+(.{2,60})", re.I)
SEARCHY = re.compile(r"\bsearch|\bfind\b|\blook ?up|\bfilter|address bar|\bjump to\b|suchen?\b", re.I)
TALKS = re.compile(r"\b(?:message|reply|comment|post|chat|write|compose|send|say|ask|tell|answer|e-?mail|mail|tweet)\b", re.I)
LEAVES = re.compile(r"/(?:[\w-]*[-_])?(?:log|sign)[-_]?(?:out|off)\b|/unsubscribe\b", re.I)

# What ends something between him and others, in every language on this list. A new language of languages.toml needs its words here too: lab/ends_test.py says which are missing.
NOUNS = dict(en="group|server|channel|chat|conversation|community|meeting|call|room|team|organi[sz]ation|workspace|space|class|club|list|event|game|party|family|user|account|contact|person|sender|number|newsletter|e-?mails?|mails?|mailing list|all",
             es="grupo|servidor|canal|chat|conversación|comunidad|reunión|llamada|sala|equipo|organización|lista|usuario|cuenta|contacto|persona|remitente|número|boletín|correos|todo", de="gruppe|server|kanal|chat|unterhaltung|community|besprechung|meeting|anruf|raum|team|organisation|liste|nutzer|benutzer|konto|kontakt|person|absender|nummer|newsletter|alle",
             fr="groupe|serveur|canal|chaîne|discussion|conversation|communauté|réunion|appel|salon|salle|équipe|organisation|liste|utilisateur|compte|contact|personne|expéditeur|numéro|newsletter|tout", pt="grupo|servidor|canal|chat|conversa|comunidade|reunião|chamada|sala|equipe|equipa|organização|lista|usuário|utilizador|conta|contato|contacto|pessoa|remetente|número|newsletter|tudo",
             it="gruppo|server|canale|chat|conversazione|community|comunità|riunione|chiamata|stanza|team|squadra|organizzazione|lista|utente|account|contatto|persona|mittente|numero|newsletter|tutto")
of = lambda c: rf"(?:{NOUNS[c]})"
ENDS = dict(                                    # these four are asked about at a single press as well, unless he said so himself
    unsubscribe=dict(en=r"unsubscribe", es=r"darse de baja|darme de baja|(?:cancelar|anular) (?:la |mi )?suscripción|desuscribir(?:se|me)?", de=r"(?:newsletter |alle )?abbestellen|(?:abo|abonnement) beenden|kündigen|deabonnieren", fr=r"(?:se |me |vous )?désabonner|(?:se |me |vous )?désinscrire|résilier",
                     pt=r"(?:cancelar|anular) (?:a |minha )?(?:inscrição|assinatura|subscrição)|descadastrar(?:-se)?", it=r"annulla (?:l['\u2019] ?)?(?:iscrizione|abbonamento)|disiscriviti|disiscrivimi|disdici", nl=r"uitschrijven|(?:abonnement )?opzeggen", pl=r"anuluj subskrypcję|zrezygnuj z subskrypcji|wypisz się", tr=r"abonelikten (?:çık|ayrıl)|aboneliği iptal et",
                     ru=r"отписаться|отменить подписку", sv=r"avprenumerera|avsluta prenumeration", ja=r"登録(?:を)?解除|配信(?:を)?停止|購読(?:を)?(?:解除|停止|中止)", zh=r"取消订阅|取消訂閱|退订|退訂", ko=r"구독 ?취소|수신 ?거부", ar=r"إلغاء الاشتراك"),
    block=dict(en=r"block(?! (?:quotes?|time|size|letters|editor|layout|types?|styles?|elements?|codes?|list|party|(?:\S+ )?(?:cookies|ads|trackers|pop-?ups|scripts|images)|calendar|height|width|diagram|\d)\b)", es=r"bloquear?(?! (?:las? |os? )?(?:pantalla|celda|panel|anuncio|cookie|tela|ecrã|célula|painé|anúncio))", de=r"blockieren", fr=r"bloquer(?! (?:l['\u2019]écran|les (?:cookies|pubs|publicités)))", pt=r"bloqueia",
               it=r"blocca(?! (?:lo )?(?:schermo|cell|riquadr|annunci|cookie|pubblicità))", nl=r"blokkeren", pl=r"zablokuj|blokuj", tr=r"engelle", ru=r"заблокировать", sv=r"blockera|blokk?er", ja=r"ブロックする|をブロック|^ブロック$", zh=r"拉黑|屏蔽|封锁|封鎖|黑名单|黑名單", ko=r"차단(?!된| 해제)", ar=r"حظر"),
    leave=dict(en=rf"(?:leave|exit|quit)(?= (?:(?:the|this|my|your) )?(?:\S+ )?{of('en')}(?!\w))|leave(?= ?$| [#@\"“]| (?!(?:(?:the|this) )?(?:an?|your|feedback|voicemail|full ?screen|reviews?|comments?|notes?|message|reply|requests?|page|site|website|tab|blank|empty|as|open|out|it|types?|balance|approvals?|polic\w+|days?|history|full|unchanged|without)\b)\S*\w\S*(?: \S+){{0,3}}$)", es=rf"(?:salir(?: de)?l?|abandonar|dejar)(?: (?:el|la|este|esta))? {of('es')}|abandonar(?= ?$)",
               de=r"(?<!vollbild )(?<!vollbildmodus )(?<!seite )verlassen|austreten", fr=rf"quitter (?:(?:le|la|ce|cette) |l['\u2019] ?)?{of('fr')}", pt=rf"(?:sair d[oae]s?t?[ae]?|abandonar|deixar)(?: (?:o|a))? {of('pt')}", it=rf"(?:esci|abbandona|lascia)(?: (?:dal|dalla|il|la|questo|questa)| dall['\u2019])? ?{of('it')}|abbandona(?= ?$)",
               nl=r"(?:groep|kanaal|server|gesprek|vergadering) verlaten|verlaten", pl=r"opuść", tr=r"ayrıl|(?:gruptan|kanaldan|sunucudan) çık", ru=r"покинуть|выйти из (?:группы|канала|чата|беседы|сообщества)", sv=r"lämna|forlad|forlat", ja=r"退会|脱退|(?:グループ|チャンネル|サーバー)(?:から|を)(?:退出|抜ける)", zh=r"退群|退出(?:群|小组|小組|频道|頻道|服务器|伺服器|聊天)", ko=r"탈퇴|(?:그룹|채널|서버|채팅방)(?:에서)? ?나가기", ar=r"مغادرة"),
    unfriend=dict(en=r"unfriend|(?:remove|delete) (?:\w+ )?(?:as )?(?:friend|connection)", es=r"eliminar (?:de|como) (?:mis )?amigos?", de=r"freundschaft beenden|(?:als )?freund(?:in)? entfernen|entfreunden", fr=r"retirer de (?:mes|la liste d['\u2019]) ?amis", pt=r"desfazer amizade|remover (?:dos )?amigos?", it=r"rimuovi dagli amici", nl=r"ontvrienden", pl=r"usuń ze znajomych", tr=r"arkadaşlıktan çıkar", ru=r"удалить из друзей", sv=r"ta bort (?:som )?vän",
                  ja=r"友達から削除|友達解除", zh=r"删除好友|刪除好友|解除好友", ko=r"친구 ?(?:끊기|삭제)", ar=r"إلغاء الصداقة"),
    # One of these is quickly put right again, thirty are not: only a list of them asks.
    unfollow=dict(en=r"unfollow", es=r"dejar de seguir", de=r"nicht mehr folgen|entfolgen", fr=r"ne plus suivre", pt=r"deixar de seguir", it=r"non seguire più|smetti di seguire", nl=r"ontvolgen|niet meer volgen", pl=r"przestań obserwować", tr=r"takibi bırak|takipten çık", ru=r"не читать", sv=r"sluta följa", ja=r"フォロー(?:を)?(?:解除|やめる)", zh=r"取消关注|取消關注|取关", ko=r"언팔로우|팔로우 ?취소", ar=r"إلغاء المتابعة"),
    report=dict(en=r"report", es=r"denunciar|reportar", de=r"melden", fr=r"signaler", pt=r"denunciar|reportar", it=r"segnala", nl=r"rapporteren|melden", pl=r"zgłoś", tr=r"şikayet et|bildir", ru=r"пожаловаться", sv=r"anmäl|rapportera", ja=r"報告|通報", zh=r"举报|舉報|檢舉", ko=r"신고", ar=r"إبلاغ"),
    decline=dict(en=r"decline|reject|refuse", es=r"rechazar", de=r"ablehnen", fr=r"refuser|rejeter|décliner", pt=r"recusar|rejeitar", it=r"rifiuta|declina", nl=r"weigeren|afwijzen", pl=r"odrzuć|odmów", tr=r"reddet", ru=r"отклонить|отказать", sv=r"avvisa|neka", ja=r"拒否|辞退|却下", zh=r"拒绝|拒絕|婉拒", ko=r"거절|거부", ar=r"رفض"),
    cancel=dict(en=r"cancel|revoke|block|leave", es=r"cancelar|anular", de=r"abbrechen|stornieren|kündigen|absagen", fr=r"annuler|résilier", pt=r"cancelar|anular", it=r"annulla|disdici", nl=r"annuleren|opzeggen", pl=r"anuluj", tr=r"iptal(?: et)?", ru=r"отменить", sv=r"avbryt|avboka", ja=r"キャンセル|解約|取り消", zh=r"取消", ko=r"취소|해지", ar=r"إلغاء"),
    ask=dict(en=r"invite|follow|subscribe|connect", es=r"invitar|seguir|suscribirse|suscribirme|conectar", de=r"einladen|folgen|abonnieren|vernetzen|verbinden", fr=r"inviter|suivre|s['\u2019]abonner|se connecter", pt=r"convidar|seguir|inscrever-se|subscrever|conectar", it=r"invita|segui|iscriviti|abbonati|collegati", nl=r"uitnodigen|volgen|abonneren", pl=r"zaproś|obserwuj|subskrybuj", tr=r"davet et|takip et|abone ol", ru=r"пригласить|подписаться",
             sv=r"bjud in|följ|prenumerera", ja=r"招待|フォロー|チャンネル登録", zh=r"邀请|邀請|关注|關注|订阅|訂閱", ko=r"초대|팔로우|구독", ar=r"دعوة|متابعة|اشتراك"),
    archive=dict(en=r"archive", es=r"archivar", de=r"archivieren", fr=r"archiver", pt=r"arquivar", it=r"archivia", nl=r"archiveren", pl=r"archiwizuj|zarchiwizuj", tr=r"arşivle", ru=r"архивировать|в архив", sv=r"arkivera|arkiver", ja=r"アーカイブ", zh=r"归档|歸檔|封存", ko=r"보관", ar=r"أرشفة"))
ALONE = ("unsubscribe", "block", "leave", "unfriend")
# How he says it himself. The words of the label count as well.
SAYS = dict(unsubscribe=r"unsubscrib(?:e|ing)|da(?:me|te|rme|rte|rse)? de baja|(?:cancel|anul)\w* (?:\w+ ){0,3}(?:suscripci|inscriç|assinatura|subscriç)\w*|desuscr[ií]b\w*|abbestell\w*|(?:bestell|meld)\w* (?:\w+ ){1,6}ab|(?:kündig|résili|désabonn|désinscri|descadastr|disiscriv|disdi)\w*|(?:annull|cancell)\w* (?:\w+ ){0,3}(?:iscrizion|abbonament)\w*|schrijf (?:\w+ ){1,6}uit|zeg (?:\w+ ){1,6}op",
            block=r"block(?:ing)?|blockier(?!t)\w*|bloque(?!ad|os?\b)\w*|blocca(?!t)\w*|blokkeer|заблокируй\w*",
            leave=r"(?:leave|leaving|exit|quit)(?! (?:it|that|them|him|her|me|an?|out|open|alone|(?:the |this |my )?(?:full ?screen|page|site|tab|app|browser|window))\b)|get (?:me )?out of|sal|salte|sácame|salir(?:me)?|abandon\w*|dej\w* (?:el|la|este|esta)|verlass\w*|tr[ei]tt?e? (?:\w+ ){1,6}aus|geh\w* (?:\w+ ){0,3}aus|quitt(?:e|er|ez|ons)|sors|sai|saia|sair|deix\w* (?:o|a|este|esta)|esci|uscire|abbandon\w*|lascia\w*|verlaat",
            unfriend=r"unfriend|(?:remove|delete) (?:\w+ ){0,4}friends?|(?:beend|kündig)\w* (?:\w+ ){0,3}freundschaft|desfa\w+ (?:a )?amizade")
UNSPACED = ("ja", "zh", "ko", "ar")             # no spaces between the words, or something that is put in front of them
def every(*tables):
    """One pattern for the words of many languages: as whole words, or anywhere where there are no spaces."""
    return re.compile(rf"(?<!\w)(?:{'|'.join(v for t in tables for c, v in t.items() if c not in UNSPACED)})(?!\w)|" + "|".join(t[c] for t in tables for c in UNSPACED), re.I)
ANYWHERE = {k: every(ENDS[k]) for k in ALONE}
FRONT = re.compile(r"\W*(?:(?:yes|ok|okay|confirm|now|also|permanently|\w+ (?:and|&|\+))\W+)*(?:block|leave|exit|quit)\b|(?!.*\b(?:block|leave|exit|quit)\b)", re.I)       # "Block Tom" and "Report and block", not "Code block"
HEAVY = every(*ENDS.values())
SAYS = {k: re.compile(rf"(?<!\w)(?:{v})(?!\w)|{ANYWHERE[k].pattern}", re.I) for k, v in SAYS.items()}
PLAIN = re.compile(rf"(?<!\w)(?:button|icon|link|entry|option|{'|'.join(NOUNS.values())})(?!\w)", re.I)        # says nothing about whom
CALLS = re.compile(r"(?<!\w)(?:call|meeting|anruf|besprechung|llamada|reunión|appel|réunion|chamada|reunião|chiamata|riunione)(?!\w)", re.I)       # to leave one is nothing, to leave the server it is on is another thing
CLAUSE = re.compile(r"[.,;:!?\u2026\u3002\uff01\uff1f\uff0c\n]+|(?<!\w)(?:but|aber|sondern|pero|mais|mas|ma)(?!\w)", re.I)
NEVER = re.compile(r"(?<!\w)(?:don['\u2019]?t|do not|never|not|no|without|nobody|how|why|what|whether|if|did|does|should|nicht|kein\w*|nie|niemals|ohne|wie|warum|ob|ne|pas|jamais|sans|comment|pourquoi|nunca|sin|cómo|não|nem|sem|como|non|mai|senza|come|perché|niet|nooit|nie|не)(?!\w)|n['\u2019](?=\w)", re.I)
AND = re.compile(r"(?<!\w)(?:and|then|und|dann|y|et|puis|e|poi|en)(?!\w)", re.I)
QUOTED = re.compile(r"[\"\u201c\u201e][^\"\u201d\u201c]*[\"\u201d\u201c]")
TELLS = re.compile(r"(?<!\w)(?:write|type|say|tell|message|reply|search|google|look up|read|explain|schreib\w*|sag\w*|such\w*|lies|escrib\w*|di|busca\w*|écri\w*|dis|cherch\w*|escrev\w*|diz|procur\w*|scriv\w*|cerc\w*)(?!\w)", re.I)
HIM = re.compile(r"\b(?:him|her|them|this|that|these|those|here|it|everyone|everybody|all)\b", re.I)
# What another program's own agent may not press for him: all that lets somebody in. The words of effect() for this count as well.
LETS = dict(en=r"allow|approve|accept|agree|always|yes|confirm|grant|trust|enable|disable|unlock|turn (?:on|off)|sign (?:in|up)|log ?in|continue with|connect", es=r"permitir|aprobar|aceptar|acepto|siempre|sí|confirmar|conceder|confiar|activar|desactivar|habilitar|deshabilitar|desbloquear|iniciar sesión|registrarse|continuar con|conectar",
             de=r"erlauben|zulassen|genehmigen|annehmen|akzeptieren|zustimmen|immer|ja|bestätigen|vertrauen|aktivieren|deaktivieren|einschalten|ausschalten|entsperren|anmelden|einloggen|registrieren|weiter mit|verbinden", fr=r"autoriser|approuver|accepter|toujours|oui|confirmer|accorder|activer|désactiver|déverrouiller|se connecter|s['\u2019]inscrire|continuer avec",
             pt=r"permitir|aprovar|aceitar|aceito|sempre|confirmar|conceder|confiar|ativar|desativar|activar|desbloquear|entrar|iniciar sessão|fazer login|cadastrar-se|continuar com|conectar", it=r"consenti|approva|accetta|accetto|sempre|sì|conferma|concedi|autorizza|attiva|disattiva|abilita|disabilita|sblocca|accedi|registrati|continua con|collega",
             nl=r"toestaan|goedkeuren|accepteren|altijd|ja|bevestigen|vertrouwen|inschakelen|uitschakelen|inloggen|aanmelden|doorgaan met", pl=r"zezwól|zatwierdź|akceptuj|zaakceptuj|zawsze|tak|potwierdź|ufaj|włącz|wyłącz|odblokuj|zaloguj(?: się)?|połącz", tr=r"izin ver|onayla|kabul et|her zaman|evet|güven|etkinleştir|devre dışı bırak|giriş yap|bağlan", ru=r"разрешить|одобрить|принять|всегда|да|подтвердить|доверять|включить|отключить|войти|подключить",
             sv=r"tillåt|godkänn|acceptera|alltid|bekräfta|aktivera|inaktivera|logga in|anslut", ja=r"許可|承認|同意|常に|はい|確認|信頼|有効|無効|ログイン|サインイン|接続", zh=r"允许|允許|批准|接受|同意|始终|始終|确认|確認|信任|启用|啟用|禁用|登录|登入|连接", ko=r"허용|승인|동의|항상|예$|확인|신뢰|사용 ?설정|로그인|연결", ar=r"السماح|موافق|دائما|نعم|تأكيد|تفعيل|تسجيل الدخول")
GIVES = every(LETS)
# Things nobody minds even two hundred times, and signs without a word. Of any other button a long list is asked about, whatever language it is in.
MILD = dict(en=r"like|love|heart|star|favou?rite|bookmark|save|pin|tick|check|select|choose|add|mark|read|done|complete|expand|collapse|show|hide|see|view|more|open|close|play|copy|upvote|dismiss|undo|unlike|unstar|unpin", es=r"me gusta|favorito|guardar|marcar|seleccionar|añadir|agregar|hecho|leído|mostrar|ver|más|abrir|copiar|expandir",
             de=r"gefällt mir|favorit|merken|speichern|markieren|auswählen|hinzufügen|erledigt|gelesen|anzeigen|mehr|öffnen|kopieren|aufklappen", fr=r"j['\u2019]aime|favori|enregistrer|marquer|sélectionner|ajouter|terminé|lu|afficher|voir|plus|ouvrir|copier", pt=r"curtir|gosto|favorito|salvar|guardar|marcar|selecionar|adicionar|feito|concluído|lido|mostrar|ver|mais|abrir|copiar", it=r"mi piace|preferito|salva|segna|seleziona|aggiungi|fatto|letto|mostra|vedi|altro|apri|copia",
             nl=r"vind ik leuk|opslaan|markeren|toevoegen|gelezen|meer", pl=r"lubię to|zapisz|zaznacz|dodaj|więcej", tr=r"beğen|kaydet|işaretle|ekle|daha fazla", ru=r"нравится|сохранить|отметить|добавить|ещё", sv=r"gilla|spara|markera|lägg till|visa", ja=r"いいね|お気に入り|保存|選択|追加|完了|既読|もっと", zh=r"赞|讚|喜欢|喜歡|收藏|保存|选择|選擇|添加|完成|已读|更多", ko=r"좋아요|즐겨찾기|저장|선택|추가|완료|읽음|더 ?보기", ar=r"إعجاب|حفظ|تحديد|إضافة|المزيد")
LIGHT = every(MILD)


def heavy(label):
    """Is a whole list of these something to ask about?"""
    return bool(HEAVY.search(label or ""))


def unknown(label):
    """Does nothing here know this one as harmless?"""
    return bool(re.search(r"\w", label or "")) and not LIGHT.search(label)


def ends(label, loose=False):
    """Which of the four this button does, or nothing. loose: somebody describes it, "the Block button next to Tom"."""
    label = " ".join(str(label or "").split())
    return next((k for k in ALONE if ANYWHERE[k].search(label) and (loose or k not in ("block", "leave") or FRONT.match(label))), None) if len(label) <= 80 else None


def about(label):
    """Whom or what it names beside what it does: Tom in "Block Tom", nothing in "Block user"."""
    kind = ends(label, True)
    rest = PLAIN.sub(" ", ANYWHERE[kind].sub(" ", label)) if kind else label
    return rest if words.strange(rest, "")[1] else ""


def named(kind, label, said):
    """Did he ask for this himself, in so many words? "Block Tom" is that for Block and for Block Tom, not for Block Ana. "Don't block him" and "how do I block somebody" are not."""
    orders = [part for x in CLAUSE.split(QUOTED.sub(" ", said or "")) if not NEVER.search(x) for part in AND.split(x)]
    said = [x for x in orders if (m := SAYS[kind].search(x)) and not TELLS.search(x[:m.start()])]
    if not said or kind == "leave" and any(map(CALLS.search, said)) and PLAIN.search(label) and not CALLS.search(label):
        return False
    new, count = words.strange(about(label), " ".join(orders))
    names = " ".join(w for x in said for w in SAYS[kind].sub(" ", x).split() if w[0].isupper())
    others, many = words.strange(PLAIN.sub(" ", names), label)      # whom he named and the button does not: "Block Tom Jones" is not Block Tom Smith, also not on "this page"
    return not count or (not others and (len(new) < count or any(map(HIM.search, said))) if new else len(others) < many or not many)


def unasked(label, said, loose=False):
    """Does this button end something that he did not name?"""
    kind = ends(label, loose)
    return bool(kind) and not named(kind, label, said)


def ending(text, said):
    """The sentence of a dialog that asks about such a thing, if he did not name it: "Block Tom?" above an OK."""
    return next((s for s in sentences(text) if re.search(r"[?？]", s) and any(ANYWHERE[k].search(s.rstrip("?？ ")) and not named(k, "", said) for k in ALONE)), None)


# Formulas that reach out of their file: to the internet, to other files, to other programs. INDIRECT can name another file in pieces. What stands in a page must not be able
# to talk the planner into one: =IMAGE("http://..."&A1) hands the cell to a stranger. In Excel their names are in his language.
REACH = ("WEBSERVICE FILTERXML HYPERLINK IMAGE IMPORT RTD DDE CALL REGISTER EXEC SQL.REQUEST STOCKHISTORY CUBE INDIRECT WEBDIENST BILD INDIREKT SERVICEWEB LIEN_HYPERTEXTE SERVICIOWEB HIPERVINCULO "
         "IMAGEN INDIRECTO SERVIZIO.WEB COLLEG.IPERTESTUALE IMMAGINE INDIRETTO SERVIÇOWEB HIPERLINK HIPERLIGAÇÃO IMAGEM INDIRETO").split()
NAMES = "|".join(re.escape(x) + dict(IMPORT=r"\w+", CUBE=r"\w+", REGISTER=r"(?:\.ID)?").get(x, "") for x in REACH)
OUTSIDE = re.compile(rf"(?i)\b(?:{NAMES})\s*[(,;)]|:/|\\\\|\][^\[\]!]*!|\||\bfile:")
SIGNED = re.compile(rf"(?i)[+@-].*?(?:\b(?:{NAMES})\s*\(|\w\|[^|]*!|\][^\[\]!]*!)", re.S)       # a sheet also takes +, - and @ for the beginning of a formula, and there most of them are just text
HALF = re.compile(r"(?i)=(?:.*[^\w.])?([^\W\d][\w.]*)", re.S)                                 # "=WEBS": the tab key writes the rest of that name
SHEET = re.compile(r"\bsheets?\b|\bexcel\b|\bcalc\b|\.(?:xls\w?|csv|tsv|ods)\b|airtable|smartsheet|/spreadsheets/|/:x:/|google tabellen|hojas de c[aá]lculo|planilhas|folhas de c[aá]lculo|fogli google", re.I)
LETTER = re.compile(r"winword|\S* (?:https?://)?docs\.google\.com/document/", re.I)                  # "Cheat sheet" in one of these is a text
QUOTED = re.compile(r'(?:^|[\t\r\n])"((?:[^"]|"")*+)"')                                              # how copied cells with a line break or a quote in them come, and a sheet takes these marks off


def sheet(window):
    """Is this a spreadsheet, as far as its program, its title and its address tell?"""
    app, url = window.app, getattr(window, "url", "")
    return bool(SHEET.search(f"{app} {getattr(window, 'title', '')} {url}")) and not LETTER.match(f"{app} {url}")


def reaches(text):
    """The formulas in this that reach out of the file, one for each cell it would fill. A plain sum is none of them."""
    text = unicodedata.normalize("NFKC", str(text or "")).strip()
    cells = [x.strip() for x in re.split(r"[\t\r\n]+", text) + [x.replace('""', '"') for x in QUOTED.findall(text)]]
    half = lambda x: (m := HALF.fullmatch(x)) and any(n.startswith(m[1].upper()) for n in REACH)
    hit = lambda x: x[:1] == "=" and (OUTSIDE.search(x) or half(x)) or SIGNED.match(x)
    return list(dict.fromkeys(filter(hit, cells))) or [text] * bool(hit(text))          # the second: one formula written on several lines


def reaching(them):
    """The question about them."""
    return f"Put in {'a formula' if len(them) == 1 else f'{len(them)} formulas'} that can reach outside this file"


def effect(label):
    """Which of the things in DOES these words on a control do, or nothing."""
    label = " ".join(str(label or "").split())
    if len(label) > 80:
        return None
    return next((k for k in DOES if k in WORDS and WORDS[k].search(label) or k in WHOLE and WHOLE[k].fullmatch(label)), None)


def wants(text):
    """Does he ask for one of these things at all?"""
    return any(x.search(text or "") for x in WORDS.values())


def alone(label):
    """Is this nothing but such a word, two at most? A file in a list may be called "Send this to Ada", an entry of a menu is called "Send"."""
    return len(label.split()) <= 2 and next((k for k in WORDS if (m := WORDS[k].match(label)) and m.end() >= .5 * len(label)), None)


def icon(target):
    """The same for an icon that somebody describes."""
    return effect(target) or next((k for k, x in ICON.items() if x.search(target)), None)


def coded(*names):
    """What the program itself calls a control that has no name: "btnDelete", "send-button"."""
    text = re.sub(r"[^A-Za-z]+", " ", re.sub(r"(?<=[a-z])(?=[A-Z])", " ", " ".join(str(n or "") for n in names)))
    return next((k for k, x in CODE.items() if x.search(text)), None)


def vague(label):
    return "yes" if YES.fullmatch(label) else "no" if NO.fullmatch(label) else None


def question(text, label="OK", dialog=True):
    """What a window wants to know: (what this button then does, the sentence that says so), or nothing if it only tells something.
    "Delete 3 files?" is a question, "3 files were deleted" is news. Outside a dialog, and for "Save" or "Next", only a plain question or a price counts."""
    said = sentences(text)
    if vague(label) == "no":
        hit = next((s for s in said if KEEPS.search(s)), None)
        return hit and ("delete", hit)
    firm = dialog and PLAIN_YES.match(label)
    for s in said:
        asks = re.search(r"[?？]", s)
        if not asks and (OVER.search(s) or s.casefold().startswith(("how to ", "learn ", "tip"))):
            continue
        if not dialog and re.match(r"(?i)(?:how|what|why|where|when|which|who)\b", s):
            continue                        # a headline near a "Next", not something this page asks him
        for k in DOES:
            m = k in ASKS and ASKS[k].search(s)
            if m and (asks or k == "buy" and price(s) or firm and (not s[:m.start()].strip(" \"'\u201c") or AHEAD.search(s) or not s.isascii())):
                return k, s
    hit = next((s for s in said if FINAL.search(s)), None)
    return hit and ("sure", hit) or (("buy", "the total is " + price(text)) if price(text) else None)


def asked(card):
    """What a yes was given to, of all that stands on the card: the price, and the words of a dialog that asks something. A "Draft saved" in the window he writes a mail in is not that."""
    says = card.get("says") or ""
    return question(says) and says, card.get("cost")


def sentences(text):
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+|(?<=[\u3002！？])|\n", str(text)) if s.strip()]


def searchy(box):
    """Does Enter in this box only look something up, however its name is read? "Search messages" does. "Message #search-team" and "Search or send a message" send."""
    return all((m := SEARCHY.search(x)) and not (TALKS.search(x) and (m.start() or " or " in x)) for x in words.readings(box))


def form(rows, row):
    """The boxes that go with a button: those before it, back to the button of the form before."""
    out = []
    for r in rows:
        if r is row:
            break
        out = [] if r["role"] == "Button" and (vague(r.get("label") or "") or effect(r.get("label"))) else out + [r] if r["role"] in ("Edit", "ComboBox") else out
    return out


def details(rows):
    """Which of his details stand in this form."""
    return next((r["label"] for r in rows if r["role"] == "Edit" and r.get("value") and OWN.search(f"{r.get('label') or ''}")), None)


def receiver(rows, label="", box=""):
    """Who gets it: what stands in the To box, or the name in "Message Ada"."""
    to = next((str(r["value"]) for r in rows if r["role"] in ("Edit", "ComboBox") and r.get("value") and TO.fullmatch(r.get("label") or "")), "")
    m = None if to else next((m for x in (box, label) for m in [FOR.fullmatch((x or "").strip())] if m), None)
    return " ".join((to or (m[1] if m else "")).split())[:80]


def price(text):
    """What it costs, if the window says a total."""
    m = re.search(r"\b(?:order total|grand total|total|amount(?: due)?|you(?:'ll)? pay)\b[^\d$€\u00a3\u00a5]{0,24}([$€\u00a3\u00a5]\s?\d[\d.,]*\d|\d[\d.,]*\s?(?:€|USD|EUR|GBP))", str(text), re.I)
    return m[1] if m else ""


# One word at the start of a label, in pilot.py, and what he is told for it.
SIMPLE = dict(delete="empty|format|reset|trash|bin|recycle", buy="transfer|trade|swap|bid|donate|subscribe", install="run|restart|deploy|merge|push", post="post|repost|tweet|comment", send="submit|reply|press enter|press ctrl\\+enter",
              security="allow|always allow|grant", personal="share|accept|agree|sign up|register|join|create")
SIMPLE = {k: re.compile(rf"\W*(?:(?:yes|ok|okay|confirm|and|permanently|now|the|press)\W+)*(?:{v})\b", re.I) for k, v in SIMPLE.items()}


def card(what, row, rows, title="", box="", around="", dialog=False):
    """What stands beside the question: what it does, who gets it, where, and what else is filled in."""
    name = what.split(': "')[0]
    about = m[1] if (m := re.fullmatch(r'(?s)Press [^"]+?: ([^"].*)', what)) else ""
    does = icon(name)
    kind = (question(about, "OK") or (ends(about, True),))[0] if about else does if does in ("delete", "buy") else ends(name) or does or next((k for k, x in SIMPLE.items() if x.match(name)), None)
    kind = "personal" if about.startswith("this passes on") else kind
    lines, goes = [], kind in ("send", "post", "buy", "personal")
    to = receiver(rows, row.get("label") or "", box) if goes else ""
    rows = form(rows, row) or rows          # some have their Send above the boxes
    for r in rows if goes else ():
        value = " ".join(str(r.get("value") or "").split())
        if r["role"] == "Edit" and value and not r.get("is_password") and not searchy(r.get("label")) and value not in what and not (value == to and len(to) <= 40) and len(lines) < 6:
            lines.append(f"{(r.get('label') or 'Text')[:40]}: {value if len(value) <= 4000 else value[:4000] + f' ... and {len(value) - 4000} more characters'}")
    says = "" if about or not dialog else " ".join(around.split())
    return dict(what=what, says=says if len(says) <= 300 else says[:300] + " ...", does=DOES.get(kind, ""), to="" if to and to in name else to, place=re.sub(r"^\(\d+\+?\) | - (?:Google Chrome|Microsoft\W+Edge|Brave)$", "", title or "")[:60], cost=price(around) if kind == "buy" else "", lines=lines)
