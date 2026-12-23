# Computer-made speech for the tests, written to files. Nothing is played.
param([string]$Out, [string]$Only, [string]$Lines, [string]$Voice)          # a | in a line is a pause of 0.7 s, for a breath in the middle. -Lines: a file with name<tab>text in each row instead of the lines below. -Voice: part of the voice's name
Add-Type -AssemblyName System.Speech
$f = New-Object System.Speech.AudioFormat.SpeechAudioFormatInfo(16000,[System.Speech.AudioFormat.AudioBitsPerSample]::Sixteen,[System.Speech.AudioFormat.AudioChannel]::Mono)
$own = [ordered]@{
 hello='Hey, how is it going?'; edit='Priya actually wants five of those mats, and it is urgent.'; again='Actually, make it six.'
 add='Add an order for Ada Lovelace, two brass gears, high priority, gift wrapped.'; delete='Delete the standing mat order.'
 yes='Yes, do it.'; no='No, leave it.'; stop='Stop.'; many='Set the monitor arm to three, put a note on the cable tray saying ship by Friday, and then add an order for Grace Hopper for one desk lamp.'
 read='What is the biggest order on my screen right now?'; hard='I run a small cooking channel and I never have time to edit my videos. Should I hire an editor, or build an A I pipeline first?'
 tube='Open up YouTube from Chrome.'; news='Go to Hacker News, there is already a tab open.'; post='Post this for me: good morning everyone, building all day.'
 timer='Set a timer for eight seconds for the pasta.'; dog='Remember that my dog is called Biscuit.'; name='What is my dog called?'; quiet='Turn the volume down to thirty.'
 pic='Look at the picture on this page. What do you see?'; note='When I ask for a price, just say the number, nothing else. Write that down for whoever is building you.'
 xtab='Open the Twitter tab.'; home='Go to home.'; annoyed='That was wrong. You should have just clicked the home button.'
 lofi='Can you search for lofi hip hop?'; first='Play the first one.'; whole='Full screen it.'; small='Exit full screen.'; pause='Pause it.'
 jazz='Search YouTube for jazz and play the second one.'; top='Open Hacker News and tell me the top story.'; again2='Refresh the tab.'; shut='Close the Hacker News tab.'; bye='All right, you can turn yourself off.'
 notif='Um, open my notifications.'; roll='Can you keep scrolling, like, continuously, until I say stop?'; gotcha='Gotcha. We are going to fix that. Close the Wikipedia tab.'; faster='A little faster.'
 aloud='Read this page out loud to me.'; teach='Explain how a candlestick chart works. Draw it.'; ring='Circle the subscribe button.'; undo='Undo that.'; agents='What are my agents doing?'
 greet='Hey, what is going on?'; ears='Are you able to hear the sound that my PC is playing?'; reach='Can you message my other agents directly, like the research bot in Grok Bot?'
 hang='Give me one second.'; aside='No, I told you, it is on the kitchen table.'; imback='I am back.'; board='Draw me a diagram of how a rocket gets to orbit.'
 breath='Change the quantity of the standing mat to five,|and make it urgent.'; mind='Set the monitor arm to three.|No wait, make that four.'
 both='Two things. One, set the monitor arm to three.|And then make the standing mat urgent.'; sketch='Work out what this window is for, and sketch me a diagram of how it works.'; itself='Does Terp Pilot work with local models?'
 cando='What can you do?'; web='Who won the most recent Formula One race?'; other='Open the calculator.'; sum='What is forty seven times twelve, plus eight? Do it in the calculator.'
}
$made = $own
if ($Lines) { $made = [ordered]@{}; foreach ($row in Get-Content -LiteralPath $Lines -Encoding UTF8) { $name, $text = $row -split "`t", 2; if ($text) { $made[$name] = $text } } }
foreach ($k in $made.Keys | Where-Object { -not $Only -or $_ -in $Only.Split(',') }) { $s = New-Object System.Speech.Synthesis.SpeechSynthesizer; if ($Voice) { $s.SelectVoice(($s.GetInstalledVoices().VoiceInfo.Name -like "*$Voice*")[0]) }; $s.SetOutputToWaveFile("$Out\$k.wav",$f); $p = New-Object System.Speech.Synthesis.PromptBuilder; $n = 0; foreach ($part in $made[$k].Split('|')) { if ($n++) { $p.AppendBreak([TimeSpan]::FromMilliseconds(700)) }; $p.AppendText($part) }; $s.Speak($p); $s.Dispose() }
