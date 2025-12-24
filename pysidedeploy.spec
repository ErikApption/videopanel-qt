[app]

# title of your application
title = VideoPanel

# project root directory (relative to this config file)
project_dir = .

# source file entry point path
input_file = src/videopanel_qt/main.py

# directory where the executable output is generated
exec_directory = deployment

# path to the project file relative to project_dir (optional)
project_file = 

# application icon (optional)
icon = assets/videopanel_icon.png

[python]

# python path (filled automatically by pyside6-deploy)
python_path = /home/erik/videopanel-qt/.venv/bin/python

# python packages to install
packages = Nuitka==2.7.11

# buildozer = for deploying Android application
android_packages = buildozer==1.5.0,cython==0.29.33

[qt]

# paths to required qml files. comma separated
qml_files = src/videopanel_qt/qml/Main/Main.qml

# excluded qml plugin binaries
excluded_qml_plugins = 

# qt modules used. comma separated
modules = Core,DBus,Gui,Multimedia,Network,OpenGL,Positioning,PrintSupport,Qml,QmlMeta,QmlModels,QmlWorkerScript,Quick,QuickWidgets,WebChannel,WebEngineCore,WebEngineWidgets,Widgets

# qt plugins used by the application. only relevant for desktop deployment
plugins = accessiblebridge,egldeviceintegrations,generic,iconengines,imageformats,multimedia,networkaccess,networkinformation,platforminputcontexts,platforms,platforms/darwin,platformthemes,position,printsupport,qmllint,qmltooling,scenegraph,styles,tls,xcbglintegrations

[android]

# path to pyside wheel
wheel_pyside = 

# path to shiboken wheel
wheel_shiboken = 

# plugins to be copied to libs folder of the packaged application. comma separated
plugins = 

[nuitka]

# usage description for permissions requested by the app as found in the info.plist file
# of the app bundle. comma separated
macos.permissions = 

# mode of using nuitka. accepts standalone or onefile. default = onefile
mode = onefile

# extra nuitka arguments. extend as needed for additional data files.
extra_args = --quiet --noinclude-qt-translations --include-module=scipy._cyutility --include-module=scipy.sparse._csparsetools --include-package=scipy --include-package=sklearn --include-data-dir=sklearn/utils/_repr_html=./sklearn/utils/_repr_html --include-data-dir=fonts=./fonts --include-data-files=playlist.yaml=./playlist.yaml --include-data-files=layout.yaml=./layout.yaml --include-data-files=homeassistant.yaml=./homeassistant.yaml

[buildozer]

# build mode
# possible values = ["aarch64", "armv7a", "i686", "x86_64"]
mode = debug

# path to pyside6 and shiboken6 recipe dir
recipe_dir = 

# path to extra qt android .jar files to be loaded by the application
jars_dir = 

# if empty, uses default ndk path downloaded by buildozer
ndk_path = 

# if empty, uses default sdk path downloaded by buildozer
sdk_path = 

# other libraries to be loaded at app startup. comma separated.
local_libs = 

# architecture of deployed platform
arch = 

