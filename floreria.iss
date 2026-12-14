; Script de Inno Setup para Florería V3 (PRO)
; Define las configuraciones básicas para el instalador

[Setup]
AppId={{24B08145-E356-48DF-9CBB-C633DF18CEAF}
AppName=FloreriaApp
AppVersion=3.0
AppPublisher=Florería Local
DefaultDirName={autopf}\FloreriaApp
DefaultGroupName=FloreriaApp
OutputDir=C:\Users\ramir\Documents\Floreria\dist
OutputBaseFilename=FloreriaApp_Instalador
Compression=lzma
SolidCompression=yes
; "lowest" permite instalar la app sin privilegios de administrador obligatorios, ya que la base de datos se guarda en APPDATA
PrivilegesRequired=lowest

[Languages]
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
; Copia todos los archivos generados por PyInstaller en dist/app a la carpeta de instalación
Source: "C:\Users\ramir\Documents\Floreria\dist\app\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs

[Icons]
; Crea accesos directos en el menú de inicio y escritorio
Name: "{group}\FloreriaApp"; Filename: "{app}\app.exe"
Name: "{autodesktop}\FloreriaApp"; Filename: "{app}\app.exe"; Tasks: desktopicon

[Run]
; Opción para ejecutar la aplicación inmediatamente después de terminar la instalación
Filename: "{app}\app.exe"; Description: "{cm:LaunchProgram,FloreriaApp}"; Flags: nowait postinstall skipifsilent
