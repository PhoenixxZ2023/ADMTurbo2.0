[[ -e "/etc/reseller" ]] && msj="$(less /etc/reseller)"
[[ -z "$msj" ]] && msj="@Rufu99"

clear

source /etc/ADMRufu2.0/banner
echo "$baner"

#echo -e "\n" \
#"$(figlet -f standard "  ADMRufu2.0")\n" \
#"        RESELLER : $msj \n\n" \
#"   PARA ABRIR O ADMTURBO, DIGITE  menu \n\n"|lolcat

[[ -f /etc/ADMRufu2.0/isRoot ]] && bash /etc/ADMRufu2.0/isRoot || return 1

[[ -e /usr/lib/update-notifier/update-motd-reboot-required ]] && /usr/lib/update-notifier/update-motd-reboot-required   #ADMRufu


if [[ -f "/root/.acme.sh/acme.sh" ]]; then
	export LE_WORKING_DIR="/root/.acme.sh"
	alias acme.sh="/root/.acme.sh/acme.sh"
fi

alias remove-adm='echo REMOÇÃO LEGADA SUSPENSA'
alias menu='/etc/ADMRufu2.0/sbin/menu'
alias update-adm='echo ATUALIZAÇÃO AUTOMÁTICA SUSPENSA'
alias monitor='/etc/ADMRufu2.0/sbin/onlineUser'
alias api='/etc/ADMRufu2.0/sbin/apiMenu'
alias tgbot='/etc/ADMRufu2.0/sbin/bottelegram'
alias wsbot='/etc/ADMRufu2.0/sbin/botWhatsapp'

if [[ -f /root/ADMRufu/auto ]]; then
	menu
	#num=0
	#while [ ! -f /tmp/updateOK ]; do
	#	let ++num
	#	sleep 1
	#	if [[ num -ge 6 ]]; then
	#		break
	#	fi
	#done

	#if [[ -f /tmp/updateOK ]]; then
	#	rm -rf /tmp/updateOK
		#menu
	#	/etc/ADMRufu2.0/sbin/menu
	#fi
fi
