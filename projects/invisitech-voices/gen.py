import subprocess, json, os, sys
P = {'Liam': 'TX3LPaxmHKxFdv7VOQHJ', 'Will': 'bIHbv24MWmeRgasZH58o', 'Chris': 'iP95p4xoKVk53GoZ742B', 'Eric': 'cjVigY5qzO86Huf0OWal', 'Josh': 'TxGEqnHWrfWFTfGW9XjX'}
J = {'Daniel': 'onwK4e9ZLuTAKqWW03F9', 'George': 'JBFqnCBsd6RMkjVDRZzb', 'Brian': 'nPczCjzI2devNBz1zQrb', 'Adam': 'pNInz6obpgDQGcFmaJgB', 'Callum': 'N2lVS1w4EtoT3dcOWqwL'}
PL = ["Okay, this is going to sound impossible — but stay with me.", "So what happens if we replace electrons… with light?", "Huh. That's not what I expected at all."]
JL = ["Calculating. The probability of success is seventy-three percent.", "Light travels three hundred thousand kilometres every second. Electrons cannot keep up.", "I would advise caution, sir. This has never been attempted."]
chars = 0
for role, voices, lines in (('presenter', P, PL), ('jarvis', J, JL)):
    for name, vid in voices.items():
        for i, text in enumerate(lines + [lines[0]]):
            out = f'{role}_{name}_{i+1 if i < 3 else "1b"}.mp3'
            if os.path.exists(out) and os.path.getsize(out) > 2000: continue
            body = json.dumps({'text': text, 'model_id': 'eleven_multilingual_v2'})
            r = subprocess.run(['curl', '-s', '-o', out, '-w', '%{http_code}', '-X', 'POST', f'https://api.elevenlabs.io/v1/text-to-speech/{vid}?output_format=mp3_44100_128',
                                '-H', 'Content-Type: application/json', '--data-binary', body], capture_output=True, text=True)
            chars += len(text)
            if r.stdout != '200': print(name, i, r.stdout, open(out, errors='ignore').read()[:200]); os.remove(out); break
        print(role, name, 'done')
print('characters sent', chars)
