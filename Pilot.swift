import SwiftUI
import AppKit

let teal = Color(red:0.03,green:0.39,blue:0.35)
let navy = Color(red:0.08,green:0.16,blue:0.23)
let resources=Bundle.main.resourceURL!
let settings=NSDictionary(contentsOf:resources.appendingPathComponent("private.plist"))!
let workspace=settings["workspace"] as! String
let endpoint=settings["base"] as! String
final class Panel:NSPanel {
    override var canBecomeKey: Bool {true}
}
final class Model:ObservableObject {
    @Published var draft="901"
    @Published var crm="90001"
    @Published var owner="Demo"
    @Published var query=""
    @Published var last="Bereit für die Prüfung"
    @Published var detail="Geprüft werden Kontaktadresse, Zuständigkeit, Status und Termin. Der Mailtext bleibt außerhalb der Prüfung."
    @Published var busy=false
    @Published var passed=false
    @Published var mode=0
    @Published var mini=false
    @Published var tokens="–"
    @Published var elapsed="–"
    @Published var source=""
    @Published var date="–"
    var store:String{workspace+"/work/auto18/"}
    var locked:Bool{Int(crm) != nil && FileManager.default.fileExists(atPath:store+"once-"+crm)}
    func restore(_ file:String){
        guard let data=FileManager.default.contents(atPath:store+file+".json"),let r=try? JSONDecoder().decode([String:String].self,from:data),let id=r["crm"],let number=r["draft"],let manager=r["owner"],Int(id) != nil,Int(number) != nil else{return}
        if file != "latest" && (owner != manager || id != crm){return}
        crm=id;draft=number;owner=manager;passed=true
        last="Entwurf #"+number+" · ungesendet beim Speichern"
        source="Stand "+(r["stamp"] ?? "")+" · kein Live-Abruf"
        detail=(r["status"] ?? "")+" · "+manager+" · "+(r["signature"] ?? "")
        tokens=r["tokens"] ?? "–";date=r["date"] ?? "–";elapsed=r["seconds"] ?? "–"
    }
    init(){restore("latest");if passed {mode=3}}
    @Published var log=[String]()
    weak var panel:Panel?
    var task:Process?
    var fifo:Pipe?
    var tail=""
    func resize(){
        mini.toggle()
        guard let p=panel else{return}
        let old=p.frame
        let w:CGFloat=mini ? 390:500
        let h:CGFloat=mini ? 86:604
        p.setFrame(NSRect(x:old.maxX-w,y:old.maxY-h,width:w,height:h),display:true,animate:true)
    }
    func reset(){
        passed=false;tokens="–";elapsed="–";date="–";last="Bereit für die Prüfung";detail="Kontakt, Akte, Status und Termin werden abgeglichen. Der Mailtext bleibt außerhalb der Prüfung.";source="";log=[]
    }
    func command(){
        let text=query.lowercased()
        if text.contains("stopp") || text=="stop"{cancel();return}
        if busy{return}
        if text.contains("send") || text.contains("schick"){last="Versand ist deaktiviert";return}
        if text.contains("lokal"){mode=0}
        else if text.contains("kompakt"){mode=1}
        else if text.contains("live"){mode=2}
        else{last="Bitte „lokal“, „kompakt“ oder „live“ wählen";return}
        query="";start()
    }
    func cancel(){
        guard let p=task else{return}
        task=nil
        if p.isRunning{p.terminate()}
        fifo?.fileHandleForReading.readabilityHandler=nil
        busy=false;passed=false;last="Prüfung gestoppt";detail="Kein weiterer Eingriff in CPX."
    }
    func receive(_ line:String){
        guard !line.isEmpty else{return}
        let parts=line.components(separatedBy:"|")
        if parts.first=="DRAFT",parts.count==2{draft=parts[1];return}
        if parts.first=="OK",parts.count==7 {
            passed=true;tokens=Int(parts[3]).map{String(format:"%d",$0)} ?? "–"
            elapsed=String(format:"%.1f s",(Double(parts[4]) ?? 0)/1000)
            date=parts[2];last=mode==3 ? "Entwurf #"+draft+" offen · ungesendet" : "Kontaktdaten stimmen überein"
            detail="Offen  ·  "+parts[5] + (parts[6]=="1" ? "\nCRM-Signatur fehlt. Keine Versandfreigabe." : "\nKontakt und Zuständigkeit bestätigt. Keine Versandfreigabe.")
        }else if parts.first=="FEHLER"{
            last="Prüfung angehalten";detail=parts.dropFirst().joined(separator:" ")
        }else{last=line;log.append(line)}
    }
    func start(sample:Bool=false){
        if busy{return}
        reset()
        guard !owner.isEmpty,Int(crm) != nil,Int(draft) != nil else{last="Bitte Akte, Entwurf und Namen prüfen";return}
        var input=""
        if sample {
            guard let u=Bundle.main.url(forResource:"example",withExtension:"txt"),let v=try? String(contentsOf:u,encoding:.utf8) else{return}
            input=v;owner="Demo";draft="901";crm="90001";mode=0
        }else if mode < 2{
            input=NSPasteboard.general.string(forType:.string) ?? ""
            if !input.contains("Mail draft #") || input.utf8.count>300000{last="CPX-Seitentext fehlt";detail="Im geöffneten Entwurf außerhalb des Editors klicken, mit ⌘A und ⌘C den Seiteninhalt kopieren. Dann erneut prüfen.";return}
        }
        let payload=Data(input.utf8);let p=Process(),pipe=Pipe(),stdin=Pipe()
        guard let engine=Bundle.main.url(forResource:"engine",withExtension:"py") else{return}
        source=sample ? "Fiktives Beispiel" : ["Zwischenablage · lokal","Zwischenablage · Sonnet","CRM · Sonnet","CRM · Entwurf ohne Versand"][mode]
        p.executableURL=URL(fileURLWithPath:"/usr/bin/python3")
        p.arguments=["-E","-s","-B","-u",engine.path,["local","compact","live","create"][mode],draft,owner,crm]
        let dir=workspace+"/work/desktop18"
        p.currentDirectoryURL=URL(fileURLWithPath:dir)
        var env=ProcessInfo.processInfo.environment.filter { !["OPENAI_", "ANTHROPIC_", "CODEX_", "PYTHON", "CLAUDE_CODE_USE_"].contains(where: $0.key.hasPrefix) }
        for k in ["TMP","TEMP","TMPDIR"]{env[k]=dir+"/tmp"}
        env["XDG_CACHE_HOME"]=dir+"/cache";env["PATH"]="/usr/bin:/bin:/usr/sbin:/sbin:/opt/homebrew/bin"
        p.environment=env
        p.standardOutput=pipe;p.standardInput=stdin;p.standardError=FileHandle.nullDevice
        tail="";busy=true;last="Speicher prüfen";detail=mode==3 ? "Nur ein Entwurf. Esc stoppt weitere Schritte." : "Nur Lesezugriff. Mit Esc jederzeit stoppen.";task=p;fifo=pipe
        do{try p.run()}catch{cancel();last="Lokale Laufzeit fehlt";detail=error.localizedDescription;return}
        DispatchQueue.global().async{
            try? stdin.fileHandleForWriting.write(contentsOf:payload);try? stdin.fileHandleForWriting.close()
            while true {
                let d=pipe.fileHandleForReading.availableData
                if d.isEmpty{break}
                DispatchQueue.main.async{
                    guard self.task===p else{return}
                    self.tail += String(decoding:d,as:UTF8.self)
                    while let i=self.tail.firstIndex(of:"\n"){self.receive(String(self.tail[..<i]));self.tail.removeSubrange(...i)}
                }
            }
            p.waitUntilExit()
            DispatchQueue.main.async{
                guard self.task===p else{return}
                self.task=nil;self.busy=false
                if !self.passed && self.last != "Prüfung angehalten"{self.last="Keine Bestätigung";self.detail="Speicher und Anmeldung prüfen."}
            }
        }
    }
}
struct Desk:View {
    @ObservedObject var m:Model
    func metric(_ key:String,_ val:String)->some View {
        VStack(alignment:.leading,spacing:4){Text(key).font(.caption).foregroundColor(.secondary);Text(val).font(.system(size:15,weight:.semibold,design:.rounded)).monospacedDigit()}.frame(maxWidth:.infinity,alignment:.leading)
    }
    func field(_ name:String,_ binding:Binding<String>)->some View{
        VStack(alignment:.leading){Text(name).font(.caption);TextField(name,text:binding).textFieldStyle(.roundedBorder).onChange(of:binding.wrappedValue){_,_ in if !m.busy{m.reset();if m.mode==3 {m.last="Fallprüfung";m.detail=m.locked ? "Weitere Speicherversuche sind gesperrt." : "Fallprofil, Adresse, Verlauf und Dubletten prüfen.";if Int(m.crm) != nil {m.restore("result-"+m.crm)}}}}}
    }
    var body:some View {
        VStack(spacing:0){
            HStack(spacing:12){
                Image(systemName:"scope").font(.title2).foregroundColor(.mint)
                VStack(alignment:.leading,spacing:3){
                    Text(m.mini ? m.last : "Kontaktwerk  /  Pilot").font(.headline).lineLimit(1)
                    Text(m.mini ? m.source : "SONNET 5.5    ·    VERSAND GESPERRT").font(.system(size:10,weight:.medium)).tracking(1).foregroundColor(.mint)
                }
                Spacer()
                if m.busy {Button("Stopp"){m.cancel()}.keyboardShortcut(.cancelAction).tint(.red).buttonStyle(.borderedProminent)}
                Button(action:m.resize){Image(systemName:m.mini ? "arrow.up.left.and.arrow.down.right":"arrow.down.right.and.arrow.up.left")}.buttonStyle(.plain)
                Button(action:{m.cancel();NSApp.terminate(nil)}){Image(systemName:"xmark")}.buttonStyle(.plain)
            }.padding(.horizontal,22).frame(height:m.mini ? 86:76).foregroundColor(.white).background(navy)
            if !m.mini{
                VStack(alignment:.leading,spacing:16){
                    HStack {field("Zuständig",$m.owner);field("CRM-Akte",$m.crm);if m.mode != 3 {field("Entwurf",$m.draft)}}.disabled(m.busy)
                    Picker("",selection:$m.mode){Text("Lokal").tag(0);Text("Kompakt").tag(1);Text("Live in CPX").tag(2);Text("Entwurf").tag(3)}.labelsHidden().pickerStyle(.segmented).disabled(m.busy).onChange(of:m.mode){_,_ in if !m.busy{m.reset();if m.mode==3 {m.last="Fallprüfung";m.detail=m.locked ? "Weitere Speicherversuche sind gesperrt." : "Fallprofil, Adresse, Verlauf und Dubletten prüfen.";if Int(m.crm) != nil {m.restore("result-"+m.crm)}}}}
                    Text(["Kopierten CPX-Seitentext auf diesem Mac prüfen. Keine Modellanfrage.","Nur ausgewählte Felder des kopierten Seitentexts an Sonnet senden. Keine Adresse und kein Mailtext.","Sonnet öffnet den Entwurf über Claude in Chrome. Die App sperrt Klicks, Eingaben und Versand.","Englische Follow-ups für geprüfte Akten. Pro Akte ein Entwurf. Keine Änderung der Kontaktstufe."][m.mode]).font(.callout).foregroundColor(.secondary).frame(height:40,alignment:.topLeading)
                    HStack{
                        if m.mode==3 && m.locked && !m.busy {Text(m.passed ? "Gespeichert" : "Gesperrt").font(.callout).foregroundColor(teal)} else {Button(m.busy ? "Läuft …":(m.mode==3 ? "Entwurf speichern":"Jetzt prüfen")){m.start()}.controlSize(.large).buttonStyle(.borderedProminent).tint(teal).disabled(m.busy)}
                        Button("Beispiel laden"){m.start(sample:true)}.disabled(m.busy)
                        Spacer()
                        if settings["browser"] as? Bool == true && (m.mode != 3 || m.passed) {Button("CRM öffnen ↗"){if Int(m.draft) != nil,let u=URL(string:endpoint+"crm-drafts&id="+m.draft){NSWorkspace.shared.open(u)}}.disabled(m.busy)}
                    }
                    VStack(alignment:.leading,spacing:10){
                        HStack{
                            if m.busy{ProgressView().controlSize(.small)}else{Image(systemName:m.passed ? "checkmark.circle.fill":"circle.dotted").foregroundColor(teal)}
                            Text(m.last).font(.headline)
                        }
                        Text(m.detail).font(.callout).fixedSize(horizontal:false,vertical:true)
                        Spacer(minLength:0)
                        Text(m.source.isEmpty ? "Noch keine Daten geladen":m.source).font(.caption).foregroundColor(.secondary)
                        Divider()
                        HStack{metric("Wiedervorlage",m.date);metric("Tokens inkl. Cache",m.tokens);metric("Modellzeit",m.elapsed)}
                    }.padding(16).frame(maxWidth:.infinity,minHeight:170,alignment:.leading).background(Color(red:0.91,green:0.96,blue:0.95)).cornerRadius(14)
                    HStack{
                        Image(systemName:"waveform").foregroundColor(teal)
                        TextField("„Lokal“, „Kompakt“, „Live“ oder „Stopp“",text:$m.query).onSubmit{m.command()}.textFieldStyle(.roundedBorder)
                        Button("Ausführen"){m.command()}
                    }
                    Text("Tippen oder mit macOS diktieren  ·  Esc stoppt die Prüfung").font(.caption).foregroundColor(.secondary)
                }.padding(22)
            }
        }.frame(width:m.mini ? 390:500,height:m.mini ? 86:604,alignment:.top).background(Color.white).foregroundColor(navy).preferredColorScheme(.light)
    }
}
let app=NSApplication.shared
app.setActivationPolicy(.regular)
let m=Model()
let p=Panel(contentRect:NSRect(x:0,y:0,width:500,height:604),styleMask:[.borderless,.nonactivatingPanel],backing:.buffered,defer:false)
m.panel=p;p.isFloatingPanel=true;p.level = .floating;p.isMovableByWindowBackground=true
p.title="Kontaktwerk Pilot";p.collectionBehavior=[.canJoinAllSpaces,.fullScreenAuxiliary]
p.isOpaque=false;p.backgroundColor = .clear;p.hasShadow=true
let hosting=NSHostingView(rootView:Desk(m:m))
hosting.wantsLayer=true;hosting.layer?.cornerRadius=18;hosting.layer?.masksToBounds=true;p.contentView=hosting
if let f=NSScreen.main?.visibleFrame{p.setFrameTopLeftPoint(NSPoint(x:f.maxX-520,y:f.maxY-30))}
p.makeKeyAndOrderFront(nil);app.activate(ignoringOtherApps:true)

if CommandLine.arguments.contains("--sample"){m.start(sample:true)}
if CommandLine.arguments.contains("--live-test"){m.mode=2;m.start()}
app.run()
