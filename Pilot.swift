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
    @Published var last="Ready for review"
    @Published var detail="Checked: contact address, owner, status and follow-up date. The email text is excluded from the check."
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
        last="Draft #"+number+" · unsent when saved"
        source="As of "+(r["stamp"] ?? "")+" · saved result"
        detail=(r["status"] ?? "")+" · "+manager+" · "+((r["signature"] ?? "").contains("signiert") ? "Signed in the email body" : (r["signature"] ?? ""))
        tokens=r["tokens"] ?? "–";date=r["date"] ?? "–";elapsed=r["seconds"] ?? "–"
    }
    init(){
        if settings["browser"] as? Bool == true {
            owner=settings["owner"] as? String ?? "";crm="";draft="";mode=2
        }
    }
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
        let h:CGFloat=mini ? 86:644
        p.setFrame(NSRect(x:old.maxX-w,y:old.maxY-h,width:w,height:h),display:true,animate:true)
    }
    func reset(){
        passed=false;tokens="–";elapsed="–";date="–";last="Ready for review";detail="Check the recipient, record, status and follow-up date. Email content is excluded.";source="";log=[]
    }
    func command(){
        let text=query.lowercased()
        if text.contains("stop"){cancel();return}
        if busy{return}
        if text.contains("send"){last="Sending is disabled";return}
        if text.contains("local"){mode=0}
        else if text.contains("compact"){mode=1}
        else if text.contains("live"){mode=2}
        else{last="Please choose “local”, “compact” or “live”";return}
        query="";start()
    }
    func cancel(){
        guard let p=task else{return}
        task=nil
        if p.isRunning{p.terminate()}
        fifo?.fileHandleForReading.readabilityHandler=nil
        busy=false;passed=false;last="Check stopped";detail="No further intervention in CPX."
    }
    func receive(_ line:String){
        guard !line.isEmpty else{return}
        let parts=line.components(separatedBy:"|")
        if parts.first=="DRAFT",parts.count==2{draft=parts[1];return}
        if parts.first=="OK",parts.count==7 {
            passed=true;tokens=Int(parts[3]).map{String(format:"%d",$0)} ?? "–"
            elapsed=String(format:"%.1f s",(Double(parts[4]) ?? 0)/1000)
            date=parts[2];last=mode==3 ? "Draft #"+draft+" open · unsent" : "Contact details match"
            detail="Open  ·  "+parts[5] + (parts[6]=="1" ? "\nCRM signature missing. No send approval." : "\nContact and owner confirmed. No send approval.")
        }else if parts.first=="ERROR"{
            last="Check stopped";detail=parts.dropFirst().joined(separator:" ")
        }else{last=line;log.append(line)}
    }
    func start(sample:Bool=false){
        if busy{return}
        reset()
        guard !owner.isEmpty,Int(crm) != nil,(mode==3 || Int(draft) != nil) else{last="Please check record, draft and names";return}
        var input=""
        if sample {
            guard let u=Bundle.main.url(forResource:"example",withExtension:"txt"),let v=try? String(contentsOf:u,encoding:.utf8) else{return}
            input=v;owner="Demo";draft="901";crm="90001";mode=0
        }else if mode < 2{
            input=NSPasteboard.general.string(forType:.string) ?? ""
            if !input.contains("Mail draft #") || input.utf8.count>300000{last="CPX page text missing";detail="In the open draft, click outside the editor and copy the page content with ⌘A and ⌘C. Then check again.";return}
        }
        let payload=Data(input.utf8);let p=Process(),pipe=Pipe(),stdin=Pipe()
        guard let engine=Bundle.main.url(forResource:"engine",withExtension:"py") else{return}
        source=sample ? "Fictional example" : ["Clipboard · local","Clipboard · Sonnet","CRM · Sonnet","CRM · Draft without sending"][mode]
        p.executableURL=URL(fileURLWithPath:"/usr/bin/python3")
        p.arguments=["-E","-s","-B","-u",engine.path,["local","compact","live","create"][mode],draft,owner,crm]
        let dir=workspace+"/work/desktop18"
        p.currentDirectoryURL=URL(fileURLWithPath:dir)
        var env=ProcessInfo.processInfo.environment.filter { !["OPENAI_", "ANTHROPIC_", "CODEX_", "PYTHON", "CLAUDE_CODE_USE_"].contains(where: $0.key.hasPrefix) }
        for k in ["TMP","TEMP","TMPDIR"]{env[k]=dir+"/tmp"}
        env["XDG_CACHE_HOME"]=dir+"/cache";env["PATH"]="/usr/bin:/bin:/usr/sbin:/sbin:/opt/homebrew/bin"
        p.environment=env
        p.standardOutput=pipe;p.standardInput=stdin;p.standardError=FileHandle.nullDevice
        tail="";busy=true;last="Checking storage";detail=mode==3 ? "One draft only. Esc stops further actions." : "Read only. Press Esc to stop.";task=p;fifo=pipe
        do{try p.run()}catch{cancel();last="Local runtime missing";detail=error.localizedDescription;return}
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
                if !self.passed && self.last != "Check stopped"{self.last="No confirmation";self.detail="Check storage and sign-in."}
            }
        }
    }
}
struct Activity:Decodable {
    let owner,crm,phase,kind:String
    let at:Double
    var draft,publisher,status,followup,decision,model,history:String?
    var tokens,ms,step,total:Int?
    var done:Bool?
}
struct Monitor:View {
    @ObservedObject var m:Model
    @State private var confirmTest=false
    @State private var testRunning=false
    @State private var testError=false
    var manager:String {settings["test_owner"] as? String ?? settings["owner"] as? String ?? "—"}
    func test(){
        let proc=Process()
        proc.executableURL=URL(fileURLWithPath:"/usr/bin/python3")
        proc.arguments=["-E","-s","-B",resources.appendingPathComponent("lifecycle.py").path,"--simulate"]
        proc.currentDirectoryURL=resources
        var env=ProcessInfo.processInfo.environment
        for key in ["TMPDIR","TMP","TEMP","CLAUDE_CODE_TMPDIR"] {env[key]=workspace+"/work/desktop18/tmp"}
        env["XDG_CACHE_HOME"]=workspace+"/work/desktop18/cache"
        proc.environment=env
        testRunning=true
        proc.terminationHandler={ p in DispatchQueue.main.async {
            testRunning=false
            testError=p.terminationStatus != 0
        }}
        do {try proc.run()} catch {testRunning=false;testError=true}
    }
    @State private var item:Activity?
    @State private var now=Date()
    let timer=Timer.publish(every:0.6,on:.main,in:.common).autoconnect()
    func reload(){
        now=Date()
        let url=URL(fileURLWithPath:workspace+"/work/desktop18/activity.json")
        item=(try? Data(contentsOf:url)).flatMap{try? JSONDecoder().decode(Activity.self,from:$0)}
    }
    func tile(_ title:String,_ value:String)->some View {
        VStack(alignment:.leading,spacing:6){
            Text(title).font(.caption).foregroundColor(.secondary)
            Text(value).font(.system(size:16,weight:.semibold,design:.rounded)).lineLimit(1).minimumScaleFactor(0.65)
        }.frame(maxWidth:.infinity,alignment:.leading)
    }
    var body:some View {
        let age=now.timeIntervalSince1970-(item?.at ?? 0)
        let active=item != nil && item?.done != true && age>=0 && age<110
        let held=item?.decision?.hasPrefix("HOLD")==true
        VStack(alignment:.leading,spacing:19){
            HStack{
                Circle().fill(active ? Color.green : held ? Color.orange : Color.gray).frame(width:9,height:9)
                Text(active ? "PILOT 2.1   /   LIVE" : item == nil ? "WAITING FOR CLAUDE" : item?.done == true ? "LAST CHECK" : "NO RECENT UPDATE").font(.caption.bold()).tracking(1)
                Spacer()
                if let a=item {Text(Date(timeIntervalSince1970:a.at),format:.dateTime.day().month().hour().minute().second()).font(.caption.monospacedDigit())}
            }
            HStack{tile("Account manager",item?.owner ?? "—");tile("CRM record",item?.crm ?? "—");if let log=item?.history {tile("Verified log",log)} else {tile("Draft",item?.draft.map{"#"+$0} ?? "—")}}
            VStack(alignment:.leading,spacing:12){
                Text(item?.publisher ?? item?.kind ?? "Follow a review").font(.title2.bold()).lineLimit(1)
                Text(item?.phase ?? "Start a live check in Claude Code or Pilot.").font(.callout)
                if active {ProgressView(value:Double(item?.step ?? 0),total:Double(item?.total ?? 8)).tint(teal)}
                if let note=item?.decision {Text(note).font(.callout.bold()).foregroundColor(held ? Color(red:0.58,green:0.26,blue:0) : teal)}
                Divider()
                HStack{tile("CRM status",item?.status ?? "—");tile("Follow-up",item?.followup ?? "—")}
            }.padding(17).frame(maxWidth:.infinity,alignment:.leading).background(teal.opacity(0.08)).cornerRadius(14)
            HStack{tile("Tokens incl. cache",item?.tokens?.formatted() ?? "—");tile("Model time",item?.ms.map{String(format:"%.1f s",Double($0)/1000)} ?? "—")}
            if settings["browser"] as? Bool == true && (settings["manager_id"] != nil || settings["test_id"] != nil) {
                Button(testRunning ? "Running simulation…" : "New CRM test…"){confirmTest=true}
                    .disabled(active || testRunning || m.busy)
                    .alert("Create a real test record?",isPresented:$confirmTest){
                        Button("Cancel",role:.cancel){}
                        Button("Create test and log both stages"){test()}
                    } message:{Text("Owner · "+manager+"\nCreates one permanent TEST record with no email address. Saves simulated First and Second Contact notes and updates both statuses. No email or reminder.")}
                    .alert("Test stopped. Check the CRM before repeating.",isPresented:$testError){Button("OK"){}}
            }
            Spacer(minLength:0)
            HStack{
                Text(item?.model ?? "Updates during checks only").font(.caption).foregroundColor(.secondary)
                Spacer()
                if let a=item,Int(a.crm) != nil,settings["browser"] as? Bool == true {
                    Button("Open record ↗"){if let u=URL(string:endpoint+"crm-details-new&id="+a.crm){NSWorkspace.shared.open(u)}}
                }
            }
        }.onReceive(timer){_ in reload()}.onAppear{reload()}
    }
}


struct Desk:View {
    @State private var tracking=settings["guide"] as? Bool == true && !CommandLine.arguments.contains("--sample") && !CommandLine.arguments.contains("--live-test")
    @ObservedObject var m:Model
    func metric(_ key:String,_ val:String)->some View {
        VStack(alignment:.leading,spacing:4){Text(key).font(.caption).foregroundColor(.secondary);Text(val).font(.system(size:15,weight:.semibold,design:.rounded)).monospacedDigit()}.frame(maxWidth:.infinity,alignment:.leading)
    }
    func field(_ name:String,_ binding:Binding<String>)->some View{
        VStack(alignment:.leading){Text(name).font(.caption);TextField(name,text:binding).textFieldStyle(.roundedBorder).onChange(of:binding.wrappedValue){_,_ in if !m.busy{m.reset();if m.mode==3 {m.last="Case check";m.detail=m.locked ? "Further save attempts are blocked." : "Check case profile, address, history and duplicates.";if Int(m.crm) != nil {m.restore("result-"+m.crm)}}}}}
    }
    var body:some View {
        VStack(spacing:0){
            HStack(spacing:12){
                Image(systemName:"scope").font(.title2).foregroundColor(.mint)
                VStack(alignment:.leading,spacing:3){
                    Text(m.mini ? (tracking ? "Activity monitor" : m.last) : "Kontaktwerk  /  Pilot").font(.headline).lineLimit(1)
                    Text(m.mini ? m.source : "SONNET AUTO    ·    SENDING LOCKED").font(.system(size:10,weight:.medium)).tracking(1).foregroundColor(.mint)
                }
                Spacer()
                if m.busy {Button("Stop"){m.cancel()}.keyboardShortcut(.cancelAction).tint(.red).buttonStyle(.borderedProminent)}
                Button(action:m.resize){Image(systemName:m.mini ? "arrow.up.left.and.arrow.down.right":"arrow.down.right.and.arrow.up.left")}.buttonStyle(.plain)
                Button(action:{m.cancel();NSApp.terminate(nil)}){Image(systemName:"xmark")}.buttonStyle(.plain)
            }.padding(.horizontal,22).frame(height:m.mini ? 86:76).foregroundColor(.white).background(navy)
            if !m.mini{
                VStack(alignment:.leading,spacing:14){
                    if settings["guide"] as? Bool == true {
                        Picker("",selection:$tracking){Text("Activity").tag(true);Text("Manual check").tag(false)}.pickerStyle(.segmented).labelsHidden().disabled(m.busy)
                    }
                    if tracking { Monitor(m:m) } else {
                    HStack {field("Owner",$m.owner);field("CRM record",$m.crm);if m.mode != 3 {field("Draft",$m.draft)}}.disabled(m.busy)
                    Picker("",selection:$m.mode){Text("Local").tag(0);Text("Compact").tag(1);Text("Live in CPX").tag(2);if settings["drafts"] as? Bool == true {Text("Draft").tag(3)}}.labelsHidden().pickerStyle(.segmented).disabled(m.busy).onChange(of:m.mode){_,_ in if !m.busy{m.reset();if m.mode==3 {m.last="Case check";m.detail=m.locked ? "Further save attempts are blocked." : "Check case profile, address, history and duplicates.";if Int(m.crm) != nil {m.restore("result-"+m.crm)}}}}
                    Text(["Check copied CPX page text on this Mac. No model request.","Send only selected fields of the copied page text to Sonnet. No address and no email text.","Sonnet checks the draft in read-only mode. Freefall Guide shows the latest successful live check for five minutes.","English follow-ups for reviewed records. One draft per record. No change to contact level."][m.mode]).font(.callout).foregroundColor(.secondary).frame(height:40,alignment:.topLeading)
                    HStack{
                        if m.mode==3 && m.locked && !m.busy {Text(m.passed ? "Saved" : "Locked").font(.callout).foregroundColor(teal)} else {Button(m.busy ? "Running …":(m.mode==3 ? "Save draft":"Check now")){m.start()}.controlSize(.large).buttonStyle(.borderedProminent).tint(teal).disabled(m.busy)}
                        if settings["guide"] as? Bool == true && m.mode == 2 {
                            Button("Freefall Guide"){m.mode=2;m.start()}.disabled(m.busy).help("Check this draft live and share a minimal review card with the local Claude Code project for five minutes.")
                        } else {Button("Load example"){m.start(sample:true)}.disabled(m.busy)}
                        Spacer()
                        if settings["browser"] as? Bool == true && (m.mode != 3 || m.passed) {Button("Open CRM ↗"){if Int(m.draft) != nil,let u=URL(string:endpoint+"crm-drafts&id="+m.draft){NSWorkspace.shared.open(u)}}.disabled(m.busy)}
                    }
                    VStack(alignment:.leading,spacing:10){
                        HStack{
                            if m.busy{ProgressView().controlSize(.small)}else{Image(systemName:m.passed ? "checkmark.circle.fill":"circle.dotted").foregroundColor(teal)}
                            Text(m.last).font(.headline)
                        }
                        Text(m.detail).font(.callout).fixedSize(horizontal:false,vertical:true)
                        Spacer(minLength:0)
                        Text(m.source.isEmpty ? "No data loaded yet":m.source).font(.caption).foregroundColor(.secondary)
                        Divider()
                        HStack{metric("Follow-up",m.date);metric("Tokens incl. cache",m.tokens);metric("Model time",m.elapsed)}
                    }.padding(16).frame(maxWidth:.infinity,minHeight:170,alignment:.leading).background(Color(red:0.91,green:0.96,blue:0.95)).cornerRadius(14)
                    HStack{
                        Image(systemName:"waveform").foregroundColor(teal)
                        TextField("“Local”, “Compact”, “Live” or “Stop”",text:$m.query).onSubmit{m.command()}.textFieldStyle(.roundedBorder)
                        Button("Run"){m.command()}
                    }
                    Text("Manual inputs   ·   Esc stops the check").font(.caption).foregroundColor(.secondary)
                    }
                }.padding(22)
            }
        }.frame(width:m.mini ? 390:500,height:m.mini ? 86:644,alignment:.top).background(Color.white).foregroundColor(navy).preferredColorScheme(.light)
    }
}
let app=NSApplication.shared
app.setActivationPolicy(.regular)
let m=Model()
let p=Panel(contentRect:NSRect(x:0,y:0,width:500,height:644),styleMask:[.borderless,.nonactivatingPanel],backing:.buffered,defer:false)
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
