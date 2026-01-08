import time, random, string, re, imaplib, email as email_lib, requests, tls_client, uuid, json, os, webbrowser, base64
from helper.colors import color_gray, color_reset, color_magenta
from helper.headers import mailbox_headers, discord_headers
from helper.random_chars import random_chars
from camoufox.sync_api import Camoufox
from pystyle import Colorate, Colors
from typing import Optional, Tuple
from urllib.parse import urlparse




with open('./config/config.json') as file:
	data = json.load(file)
	



MAILBOX_SESSION = data['mailbox_session']
DOMAIN = data['domain']
CHARS_AMOUNT = data['chars_amount']
PASSWORD = data['password']
PROXY_ENABLED = data['proxy']['enabled']
HUMANIZER = data['humanizer']['enabled']
AVATAR = data['humanizer']['avatar']
PRONOUS = data['humanizer']['pronouns']
BIO = data['humanizer']['bio']
DISPLAY_NAME = data['humanizer']['display_name']


# Load proxy list
PROXY_LIST = []
if PROXY_ENABLED:
	with open('./config/proxies.txt', 'r') as f:
		for line in f:
			line = line.strip()
			if line:
				# Add http:// if not present
				if not line.startswith('http://') and not line.startswith('https://'):
					line = 'http://' + line
				PROXY_LIST.append(line)




def get_random_proxy():
	if PROXY_ENABLED and PROXY_LIST:
		return random.choice(PROXY_LIST)
	return None



def create_mailbox():
	chars = random_chars(CHARS_AMOUNT)
	email = f"{chars}@{DOMAIN}"
	error = False


	cookies = {
		'session': MAILBOX_SESSION
	}


	data = {
		'action': 'generate_custom_email',
		'local_part': chars,
		'domain_part': DOMAIN,
	}


	rr = requests.post("https://dashboard.dylojestem.com/emails/create", headers = mailbox_headers, data = data, cookies = cookies)
	

	if rr.status_code == 200:
		safe_email = re.escape(email)
		row_match = re.search(r'<tr[^>]*data-email="' + safe_email + r'"[^>]*>(.*?)</tr>', rr.text, re.DOTALL)

		if row_match:
			row_content = row_match.group(1)
			spans = re.findall(r'<span class="font-mono text-slate-700">([^<]+)</span>', row_content)
				
			if len(spans) >= 3:
				try:
					imap_password = spans[2].strip()
					mail_password = spans[1].strip()
				
				except:
					error = True

			else:
				error = True

		else:
			error = True

	else:
		error = True
		
		
	if error:
		print(f'{color_magenta}[{color_reset}{color_gray}GENERATOR{color_reset}{color_magenta}]{color_reset} ' + Colorate.Horizontal(Colors.purple_to_blue, f"Mailbox -> ") + Colorate.Horizontal(Colors.red_to_yellow, f"Can't create mailbox!"))
		input()


	return email, imap_password, mail_password




def random_birthday():
	day = str(random.randint(1, 28))
	month = random.choice(["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"])
	year = str(random.randint(1980, 2005))

	return day, month, year




def get_verification_link(email, password, timeout=60):
	imap_host = "mail.bettermail.pl"
	imap_port = 993
	start_time = time.time()


	while time.time() - start_time < timeout:
		try:
			mail = imaplib.IMAP4_SSL(imap_host, imap_port)

			try:
				mail.login(email, password)

			except:
				print(f'{color_magenta}[{color_reset}{color_gray}GENERATOR{color_reset}{color_magenta}]{color_reset} ' + Colorate.Horizontal(Colors.purple_to_blue, f"Mailbox -> ") + Colorate.Horizontal(Colors.red_to_yellow, f"Can't find verify link!"))

			mail.select("INBOX")
			status, messages = mail.search(None, '(UNSEEN)')
			
			if status == "OK":
				msg_ids = messages[0].split()

				if msg_ids:
					latest_id = msg_ids[-1]
					_, msg_data = mail.fetch(latest_id, "(RFC822)")
					
					for response_part in msg_data:
						if isinstance(response_part, tuple):
							msg = email_lib.message_from_bytes(response_part[1])
							body = ""
							content_type = ""
							
							if msg.is_multipart():
								for part in msg.walk():
									content_type = part.get_content_type()
									if content_type in ["text/plain", "text/html"]:
										try:
											body = part.get_payload(decode=True).decode()
											break

										except:
											pass
							else:
								try:
									content_type = msg.get_content_type()
									body = msg.get_payload(decode=True).decode()

								except:
									pass

							if body:
								verify_link = None
								
								if content_type == "text/html":
									a_tags = re.finditer(r'<a[^>]+href=["\']([^"\']+)["\'][^>]*>([^<]+)</a>', body, re.IGNORECASE)

									for match in a_tags:
										href = match.group(1)
										text = match.group(2).strip()

										if 'Verify Email' in text or 'Zweryfikuj' in text or 'verify' in text.lower():
											verify_link = href
											break
								
								if not verify_link:
									match = re.search(r'https?://click\.discord\.com/ls/click\?upn=([^\s&"\'<]+)', body)

									if match:
										verify_link = match.group(0)
								
								if verify_link:
									mail.logout()
									return verify_link
			
			mail.logout()

		except Exception:
			print(f'{color_magenta}[{color_reset}{color_gray}GENERATOR{color_reset}{color_magenta}]{color_reset} ' + Colorate.Horizontal(Colors.purple_to_blue, f"Mailbox -> ") + Colorate.Horizontal(Colors.red_to_yellow, f"Can't find verify link!"))
			pass
		
		time.sleep(1)
	
	return None




def token_checker(token, email, mail_password, proxy_url=None):
	session = tls_client.Session(
		client_identifier = "chrome_120",
		random_tls_extension_order = True
	)

	if proxy_url:
		session.proxies = {
			'http': proxy_url,
			'https': proxy_url
		}

	session.get("https://discord.com")
	cookies = session.cookies.get_dict()
	session.cookies.update(cookies)


	headers = discord_headers(token)


	rr = session.get('https://discord.com/api/v9/users/@me/billing/subscriptions', headers = headers)
	
	if rr.status_code in [200, 204]:
		avatars = [f for f in os.listdir('./io/input/avatars') if f.lower().endswith((".jpg", ".jpeg", ".png", ".webp"))]

		avatar = random.choice(avatars)

		with open(f'./io/input/avatars/{avatar}', 'rb+') as file:
			image = base64.b64encode(file.read())

		payload = {
			'avatar': f"data:image/png;base64,{(image.decode('utf-8'))}",
		}

		session.patch('https://discord.com/api/v9/users/@me', headers = headers, json = payload)

			
		#################

		with open("./io/input/names.txt", "r", encoding="utf-8") as f:
			names = [line.strip() for line in f if line.strip()]

		name = random.choice(names)


		payload = {
			'global_name': f'{name}',
		}


		session.patch('https://discord.com/api/v9/users/@me', headers = headers, json = payload)


		#################


		with open("./io/input/bio.txt", "r", encoding="utf-8") as f:
			bios = [line.strip() for line in f if line.strip()]

		bio = random.choice(bios)


		payload = {
			'bio': bio,
		}


		session.patch('https://discord.com/api/v9/users/%40me/profile', headers = headers, json = payload)



	time.sleep(1)


	rr = session.get('https://discord.com/api/v9/users/@me/billing/subscriptions', headers = headers)


	if rr.status_code in [200, 204]:
		with open('./io/output/valid.txt', 'a') as file:
			file.write(f'{email}:{mail_password}:{token}\n')

		print(f'{color_magenta}[{color_reset}{color_gray}GENERATOR{color_reset}{color_magenta}]{color_reset} ' + Colorate.Horizontal(Colors.green_to_yellow, f"                 Token Valid\n"))
		print(f'{color_magenta}[{color_reset}{color_gray}GENERATOR{color_reset}{color_magenta}]{color_reset} ')



	elif rr.status_code == 403:
		with open('./io/output/locked.txt', 'a') as file:
			file.write(f'{email}:{mail_password}:{token}\n')

		print(f'{color_magenta}[{color_reset}{color_gray}GENERATOR{color_reset}{color_magenta}]{color_reset} ' + Colorate.Horizontal(Colors.red_to_yellow, f"                 Token Locked\n"))
		print(f'{color_magenta}[{color_reset}{color_gray}GENERATOR{color_reset}{color_magenta}]{color_reset} ')













def create_discord_account():
	start_time = time.time()
	
	email, imap_password, mail_password = create_mailbox()

	current_proxy = get_random_proxy()

	username = random_chars(16)
	day, month, year = random_birthday()


	print(f'{color_magenta}[{color_reset}{color_gray}GENERATOR{color_reset}{color_magenta}]{color_reset} ' + Colorate.Horizontal(Colors.purple_to_blue, f"Discord -> ") + Colorate.Horizontal(Colors.blue_to_green, f"Username: {username}"))
	print(f'{color_magenta}[{color_reset}{color_gray}GENERATOR{color_reset}{color_magenta}]{color_reset} ' + Colorate.Horizontal(Colors.purple_to_blue, f"Discord -> ") + Colorate.Horizontal(Colors.blue_to_green, f"Email:    {email}"))
	print(f'{color_magenta}[{color_reset}{color_gray}GENERATOR{color_reset}{color_magenta}]{color_reset} ' + Colorate.Horizontal(Colors.purple_to_blue, f"Discord -> ") + Colorate.Horizontal(Colors.blue_to_green, f"Password: {imap_password}"))
	print(f'{color_magenta}[{color_reset}{color_gray}GENERATOR{color_reset}{color_magenta}]{color_reset} ' + Colorate.Horizontal(Colors.purple_to_blue, f"Discord -> ") + Colorate.Horizontal(Colors.blue_to_green, f"Birthday: {day} {month} {year}"))
	print(f'{color_magenta}[{color_reset}{color_gray}GENERATOR{color_reset}{color_magenta}]{color_reset} ' + Colorate.Horizontal(Colors.purple_to_blue, f"Discord -> ") + Colorate.Horizontal(Colors.blue_to_green, f"Opening browser..."))
	print(f'{color_magenta}[{color_reset}{color_gray}GENERATOR{color_reset}{color_magenta}]{color_reset} ')
	print(f'{color_magenta}[{color_reset}{color_gray}GENERATOR{color_reset}{color_magenta}]{color_reset} ' + Colorate.Horizontal(Colors.blue_to_green, f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"))
	print(f'{color_magenta}[{color_reset}{color_gray}GENERATOR{color_reset}{color_magenta}]{color_reset} ')



	browser_args = {
		'headless': False,
		'locale': "en-US",
		'geoip': False  # Disable auto geoip check when using proxy
	}
	
	if current_proxy:
		parsed = urlparse(current_proxy)
		
		proxy_config = {
			'server': f"{parsed.scheme}://{parsed.hostname}:{parsed.port}"
		}
		
		if parsed.username and parsed.password:
			proxy_config['username'] = parsed.username
			proxy_config['password'] = parsed.password
		
		browser_args['proxy'] = proxy_config
	
	with Camoufox(**browser_args) as browser:
		page = browser.new_page()

		page.goto("https://discord.com/register", timeout = 300000, wait_until = "networkidle")

		with open('./js/index.js', 'r', encoding='utf-8') as file:
			js_code = file.read()
		
		page.evaluate(js_code)

		page.wait_for_selector('input[name="email"]', timeout=50000)
		
		page.evaluate(f'window.utils.setInput("input[name=\\"email\\"]", "{email}")')
		page.evaluate(f'window.utils.setInput("input[name=\\"username\\"]", "{username}")')
		page.evaluate(f'window.utils.setInput("input[name=\\"password\\"]", "{mail_password}")')
		
		time.sleep(0.1)
		page.evaluate(f'window.utils.setDropdown("Month", "{month}")')
		time.sleep(0.1)
		page.evaluate(f'window.utils.setDropdown("Day", "{day}")')

		time.sleep(0.1)
		page.evaluate(f'window.utils.setDropdown("Year", "{year}")')
		time.sleep(0.1)
		page.evaluate('window.utils.clickAllCheckboxes()')
		time.sleep(0.1)

		print(f'{color_magenta}[{color_reset}{color_gray}GENERATOR{color_reset}{color_magenta}]{color_reset} ' + Colorate.Horizontal(Colors.purple_to_blue, f"Discord -> ") + Colorate.Horizontal(Colors.blue_to_green, f"Submitting form..."))
		
		page.wait_for_selector('button[type="submit"]', timeout=20000)
		page.evaluate('window.utils.clickElement("button[type=\\"submit\\"]")')
		

		
		captcha_frame = None


		captcha_start = time.time()
		

		# Wait up to 2 minutes for captcha to appear
		while time.time() - captcha_start < 120:
			for iframe in page.query_selector_all("iframe"):
				src = iframe.get_attribute("src")

				if not src or "hcaptcha.com" not in src:
					continue
				
				frame = iframe.content_frame()


				if not frame:
					continue
				
				try:
					checkbox = frame.query_selector("div#checkbox")
					if checkbox and checkbox.get_attribute("aria-checked") == "false":
						checkbox.click()

				except:
					pass
				
				try:
					if frame.wait_for_selector("#menu-info", timeout=5000):
						captcha_frame = frame
						break

				except:
					continue
			
			if captcha_frame:
				break



			time.sleep(0.5)
		
		
		print(f'{color_magenta}[{color_reset}{color_gray}GENERATOR{color_reset}{color_magenta}]{color_reset} ' + Colorate.Horizontal(Colors.purple_to_blue, f"Discord -> ") + Colorate.Horizontal(Colors.blue_to_green, f"Solve the captcha manually..."))

		# Wait for token with extended timeout (10 minutes)
		token = page.evaluate('window.utils.waitForDiscordToken(600000)')



		if not token:
			print(f'\n{color_magenta}[{color_reset}{color_gray}GENERATOR{color_reset}{color_magenta}]{color_reset} ' + Colorate.Horizontal(Colors.purple_to_blue, f"Discord -> ") + Colorate.Horizontal(Colors.red_to_yellow, f"Didn't find token!"))
			input('')



		print(f'{color_magenta}[{color_reset}{color_gray}GENERATOR{color_reset}{color_magenta}]{color_reset} ' + Colorate.Horizontal(Colors.purple_to_blue, f"Discord -> ") + Colorate.Horizontal(Colors.blue_to_green, f"Checking for verification email..."))
		# Wait up to 5 minutes for verification email
		verify_link = get_verification_link(email, imap_password, timeout = 300)



		if verify_link:
			verify_page = browser.new_page()
			verify_page.goto(verify_link, wait_until="networkidle")
			time.sleep(3)  # Wait for redirect to complete
			verify_page.close()

			print(f'{color_magenta}[{color_reset}{color_gray}GENERATOR{color_reset}{color_magenta}]{color_reset} ' + Colorate.Horizontal(Colors.purple_to_blue, f"Discord -> ") + Colorate.Horizontal(Colors.blue_to_green, f"Verified token: {token[:20]}..."))

		# Wait a bit for verification to propagate
		time.sleep(5)

		os.system("cls")


		print(f'{color_magenta}[{color_reset}{color_gray}GENERATOR{color_reset}{color_magenta}]{color_reset} ' + Colorate.Horizontal(Colors.blue_to_green, f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"))
		print(f'{color_magenta}[{color_reset}{color_gray}GENERATOR{color_reset}{color_magenta}]{color_reset} ')

		token_checker(token, email, mail_password, current_proxy)

		elapsed_time = round(time.time() - start_time, 2)

		print(f'{color_magenta}[{color_reset}{color_gray}GENERATOR{color_reset}{color_magenta}]{color_reset} ' + Colorate.Horizontal(Colors.green_to_yellow, f"  Account created in {elapsed_time}s!"))
		print(f'{color_magenta}[{color_reset}{color_gray}GENERATOR{color_reset}{color_magenta}]{color_reset} ')
		print(f'{color_magenta}[{color_reset}{color_gray}GENERATOR{color_reset}{color_magenta}]{color_reset} ' + Colorate.Horizontal(Colors.blue_to_green, f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"))


		print('\n\n\n')

		page.close()

		# Wait before starting next account (cooldown)
		print(f'{color_magenta}[{color_reset}{color_gray}GENERATOR{color_reset}{color_magenta}]{color_reset} ' + Colorate.Horizontal(Colors.blue_to_green, f"Waiting 5s before next account..."))
		for i in range(5, 0, -1):
			print(f'{color_magenta}[{color_reset}{color_gray}GENERATOR{color_reset}{color_magenta}]{color_reset} ' + Colorate.Horizontal(Colors.blue_to_green, f"{i}s..."), end='\r')
			time.sleep(1)
		print()






while True:
	os.system("cls")
	create_discord_account()
