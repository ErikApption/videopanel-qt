import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Main 1.0

ColumnLayout {
    id: root

    // Configuration properties
    property bool use24HourFormat: false
    property bool showSeconds: true
    property bool showDayOfWeek: true
    // Horizontal text alignment: "left" | "center" | "right"
    property string alignment: "right"
    
    // Properties that will be updated by the timer to trigger re-evaluation
    property string currentTimeText: getCurrentTime()
    property string currentDateText: getCurrentDate()

    spacing: 0

    // Timer to update the time every second
    Timer {
        id: timeUpdateTimer
        interval: 1000  // Update every second
        running: true
        repeat: true
        onTriggered: {
            // Update time and date properties to trigger re-evaluation
            root.currentTimeText = root.getCurrentTime();
            root.currentDateText = root.getCurrentDate();
        }
    }

    // Current date display
    Text {
        text: root.currentDateText
        color: Theme.textPrimary
        font.family: Theme.family
        font.pixelSize: Theme.titleSize
        font.variableAxes: Theme.fontVariableAxes
        Layout.fillWidth: true
        horizontalAlignment: {
            switch (root.alignment) {
            case "center":
                return Text.AlignHCenter;
            case "left":
                return Text.AlignLeft;
            default:
                return Text.AlignRight;
            }
        }
    }

    // Current time display
    Text {
        text: root.currentTimeText
        color: Theme.valueDefault
        font.family: Theme.family
        font.pixelSize: Theme.valueSize
        font.bold: true
        Layout.topMargin: -20
        font.variableAxes: Theme.fontVariableAxesBold
        Layout.fillWidth: true
        horizontalAlignment: {
            switch (root.alignment) {
            case "center":
                return Text.AlignHCenter;
            case "left":
                return Text.AlignLeft;
            default:
                return Text.AlignRight;
            }
        }
    }

    // // Day of week display
    // Text {
    //     text: getCurrentDayOfWeek()
    //     color: Theme.textSecondary
    //     font.pixelSize: Theme.uiSize
    //     Layout.fillWidth: true
    //     horizontalAlignment: {
    //         switch (root.alignment) {
    //         case "center":
    //             return Text.AlignHCenter;
    //         case "left":
    //             return Text.AlignLeft;
    //         default:
    //             return Text.AlignRight;
    //         }
    //     }
    //     visible: showDayOfWeek
    // }

    // Initialize time on component completion
    Component.onCompleted: {
        currentTimeText = getCurrentTime();
        currentDateText = getCurrentDate();
    }

    function getCurrentTime() {
        var now = new Date();
        var hours = now.getHours();
        var minutes = now.getMinutes();
        var seconds = now.getSeconds();

        if (use24HourFormat) {
            // Format as HH:MM:SS or HH:MM
            var timeStr = (hours < 10 ? "0" : "") + hours + ":" + (minutes < 10 ? "0" : "") + minutes;

            if (showSeconds) {
                timeStr += ":" + (seconds < 10 ? "0" : "") + seconds;
            }

            return timeStr;
        } else {
            // 12-hour format with AM/PM
            var ampm = hours >= 12 ? 'PM' : 'AM';
            hours = hours % 12;
            hours = hours ? hours : 12; // the hour '0' should be '12'

            var timeStr = hours + ":" + (minutes < 10 ? "0" : "") + minutes;

            if (showSeconds) {
                timeStr += ":" + (seconds < 10 ? "0" : "") + seconds;
            }

            return timeStr + " " + ampm;
        }
    }

    function getCurrentDate() {
        var now = new Date();
        var year = now.getFullYear();
        var month = now.getMonth() + 1; // getMonth() returns 0-11
        var day = now.getDate();

        // Format as YYYY-MM-DD
        return getCurrentDayOfWeek() + " " + year + "-" + (month < 10 ? "0" : "") + month + "-" + (day < 10 ? "0" : "") + day;
    }

    function getCurrentDayOfWeek() {
        var now = new Date();
        var days = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"];
        return days[now.getDay()];
    }
}
