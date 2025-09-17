$(document).ready(function() {
    // 确保 DOM 加载完成后再执行
    ceshi1();
    ceshi2();
    ceshi3();
    ceshi4();
    ceshi5();
    ceshi8();

});

function ceshi9() {
    var element = document.getElementById('ceshi9'); // 替换为你的元素 ID
    if(element){
        var myChart = echarts.init(element); // 使用原生 DOM 元素
        var soilMoistureData = [3, 2, 3, 5];
        var xAxisData = ['0点', '3点', '6点', '9点'];

        console.log("土壤湿度数据:", soilMoistureData);
        console.log("X轴数据:", xAxisData);

        option = {
            tooltip: {
                trigger: 'axis'
            },
            toolbox: {
                show: true,
                feature: {
                    mark: {show: true},
                    dataView: {show: true, readOnly: false},
                    magicType: {show: true, type: ['line']}, // 只保留折线图
                    restore: {show: true},
                    saveAsImage: {show: true}
                }
            },
            grid: {
                top: 'middle',
                left: '3%',
                right: '4%',
                bottom: '3%',
                containLabel: true
            },
            legend: {
                data: ['土壤湿度等级'],
                textStyle: {color: "#fff"},

            },
            xAxis: [{
                type: 'category',
                data: xAxisData,
                axisLabel: {
                    show: true,
                    textStyle: {color: "#ebf8ac"}
                },
                axisLine: {
                    lineStyle: {color: '#01FCE3'}
                },
            }],
            yAxis: [{
                type: 'value',
                axisLabel: {
                    formatter: '{value}',
                    textStyle: {color: "#2EC7C9"},
                    padding: [0, 10, 0, 0]
                },
                axisLine: {
                    lineStyle: {color: '#01FCE3'}
                },
            }],
            series: [{
                right: '200%', // 调整为160%以移动文字更右边
                type: 'bar', // 改为柱状图
                itemStyle: {
                    normal: {
                        color: '#FFA500', // 修改为橙色
                    }
                },
                barWidth: '50%', // 设置柱子的宽度
                data: soilMoistureData,
                itemStyle: {
                    normal: {
                        color: '#AAF487',
                        borderWidth: 2,
                    }
                },
                smooth: true,
                visualMap: {
                    min: 0,
                    max: 100,
                    inRange: {
                        color: ['#76B852', '#F9D423', '#F44336'] // 渐变色
                    }
                },
            }]
        };

        setTimeout(function() {
            myChart.setOption(option);
        }, 100); // 延迟执行

        window.addEventListener('resize', function () {
            myChart.resize();
        });
    } else {
        console.log("element ceshi9 not found");
    }
}


    function ceshi1() {
         var element = document.getElementById('ceshi1'); // 替换为你的元素 ID
        if(element){
             var myChart1 = echarts.init(document.getElementById('ceshi1'));

        var ydata = [{
                name: '平均蒸发量',
                value: 20
            },
            {
                name: '净长波辐射',
                value: 15
            },
            {
                name: '平均潜在蒸发量',
                value: 15
            },
            {
                name: '地表压力',
                value: 10
            },
            {
                name: '空气湿度',
                value: 20
            },
            {
                name: '平均降雨量',
                value: 5
            },
            {
                name: '植物根部土壤湿度',
                value: 10
            },
            {
                name: '地表温度',
                value: 5
            }
        ];
        var color = ["#8d7fec", "#5085f2", "#e75fc3", "#f87be2", "#f2719a", "#fca4bb","#ff5733", "#33ff57", "#3357ff"]
        var xdata = ['平均蒸发量', "净长波辐射", "平均潜在蒸发量", "地表压力", '空气湿度','平均降雨量','植物根部土壤湿度','地表温度'];


        option = {
            /*backgroundColor: "rgba(255,255,255,1)",*/
            color: color,
            legend: {
                orient: "vartical",
                x: "left",
                top: "center",
                left: "53%",
                bottom: "0%",
                data: xdata,
                itemWidth: 8,
                itemHeight: 8,
                textStyle: {
                    color: '#fff'
                },
                /*itemGap: 16,*/
                /*formatter:function(name){
                  var oa = option.series[0].data;
                  var num = oa[0].value + oa[1].value + oa[2].value + oa[3].value+oa[4].value + oa[5].value + oa[6].value + oa[7].value+oa[8].value + oa[9].value ;
                  for(var i = 0; i < option.series[0].data.length; i++){
                      if(name==oa[i].name){
                          return ' '+name + '    |    ' + oa[i].value + '    |    ' + (oa[i].value/num * 100).toFixed(2) + '%';
                      }
                  }
                }*/

                formatter: function(name) {
                    return '' + name
                }
            },
            series: [{
                type: 'pie',
                clockwise: false, //饼图的扇区是否是顺时针排布
                minAngle: 2, //最小的扇区角度（0 ~ 360）
                radius: ["20%", "60%"],
                center: ["30%", "45%"],
                avoidLabelOverlap: false,
                itemStyle: { //图形样式
                    normal: {
                        borderColor: '#ffffff',
                        borderWidth: 1,
                    },
                },
                label: {
                    normal: {
                        show: false,
                        position: 'center',
                        formatter: '{text|{b}}\n{c} ({d}%)',
                        rich: {
                            text: {
                                color: "#fff",
                                fontSize: 14,
                                align: 'center',
                                verticalAlign: 'middle',
                                padding: 8
                            },
                            value: {
                                color: "#8693F3",
                                fontSize: 24,
                                align: 'center',
                                verticalAlign: 'middle',
                            },
                        }
                    },
                    emphasis: {
                        show: true,
                        textStyle: {
                            fontSize: 24,
                        }
                    }
                },
                data: ydata
            }]
        };
        myChart1.setOption(option);
        myChart1.on('click',  function(param) {

            setTimeout(function(){
                location.href = "https://gitee.com/iGaoWei/big-data-view";
            },20000);
        });
        setTimeout(function() {
            myChart1.on('mouseover', function(params) {
                if (params.name === ydata[0].name) {
                    myChart1.dispatchAction({
                        type: 'highlight',
                        seriesIndex: 0,
                        dataIndex: 0
                    });
                } else {
                    myChart1.dispatchAction({
                        type: 'downplay',
                        seriesIndex: 0,
                        dataIndex: 0
                    });
                }
            });

            myChart1.on('mouseout', function(params) {
                myChart1.dispatchAction({
                    type: 'highlight',
                    seriesIndex: 0,
                    dataIndex: 0
                });
            });
            myChart1.dispatchAction({
                type: 'highlight',
                seriesIndex: 0,
                dataIndex: 0
            });
        }, 1000);

        myChart1.currentIndex = -1;

        setInterval(function() {
            var dataLen = option.series[0].data.length;
            // 取消之前高亮的图形
            myChart1.dispatchAction({
                type: 'downplay',
                seriesIndex: 0,
                dataIndex: myChart1.currentIndex
            });
            myChart1.currentIndex = (myChart1.currentIndex + 1) % dataLen;
            // 高亮当前图形
            myChart1.dispatchAction({
                type: 'highlight',
                seriesIndex: 0,
                dataIndex: myChart1.currentIndex
            });
        }, 1000);

        // 使用刚指定的配置项和数据显示图表。
        /*myChart.setOption(option);*/
        window.addEventListener("resize", function() {
            myChart1.resize();
        });
        }else{
            console.log("element not found")
        }

    }


    function ceshi2() {
    var element = document.getElementById('ceshi2'); // 替换为你的元素 ID
    if (element) {
        var myChart = echarts.init($("#ceshi2")[0]);
        // 假设 soilMoistureData 是从 Excel 文件中读取的最后 30 条土壤湿度等级数据
        var soilMoistureData = [3,2,3,1,4,3,2,4,5,2,5,3,2,4,2,3,2,4,4,5,2,2,4,2,2,3,3,5,3,2];
        var xAxisData = Array.from({length: soilMoistureData.length}, (v, k) => k + 1); // 生成 1, 2, 3...

        option = {
            tooltip: {
                trigger: 'axis'
            },
            toolbox: {
                show: true,
                feature: {
                    mark: { show: true },
                    dataView: { show: true, readOnly: false },
                    magicType: { show: true, type: ['line'] }, // 只保留折线图
                    restore: { show: true },
                    saveAsImage: { show: true }
                }
            },
            grid: {
                top: 'middle',
                left: '3%',
                right: '4%',
                bottom: '3%',
                containLabel: true
            },
            legend: {
                data: ['土壤湿度等级'],
                textStyle: { color: "#fff" },

            },
            xAxis: [{
                type: 'category',
                data: xAxisData,
                axisLabel: {
                    show: true,
                    textStyle: { color: "#ebf8ac" }
                },
                axisLine: {
                    lineStyle: { color: '#01FCE3' }
                },
            }],
            yAxis: [{
                type: 'value',
                name: '土壤湿度等级',
                axisLabel: {
                    formatter: '{value}',
                    textStyle: { color: "#2EC7C9" },
                    padding: [0, 10, 0, 0]
                },
                axisLine: {
                    lineStyle: { color: '#01FCE3' }
                },
            }],
            series: [{
                name: '土壤湿度等级',
                type: 'line', // 改为折线图
                data: soilMoistureData,
                itemStyle: {
                    normal: {
                        color: '#4ac7f5', // 设置线条的颜色
                        borderColor: '#ffffff', // 设置边框颜色
                        borderWidth: 2, // 设置边框宽度
                        shadowColor: 'rgba(0, 0, 0, 0.5)', // 设置阴影颜色
                        shadowBlur: 10, // 设置阴影模糊度
                    }
                },
                smooth: true,
            }]
        };

        myChart.setOption(option);
        window.addEventListener('resize', function() {
            myChart.resize();
        })
    } else {
        console.error("Element not found");
    }
    }

    function ceshi3() {
         var element = document.getElementById('ceshi3'); // 替换为你的元素 ID
        if(element){
               var myChart = echarts.init($("#ceshi3")[0]);
        /**
         * 图标所需数据
         */
        var data = {
            value: 20.2,
            text: '-',
            color: '#4ac7f5',
            xAxis: ['设备1'],
            values: ['76'],
        }

        var seriesData = []
        var titleData = []
        data.values.forEach(function(item, index) {
            titleData.push({
                text: data.xAxis[index],
                left: 50 * (index + 1) - .5 + '%',
                top: '60%',

                textAlign: 'center',
                textStyle: {
                    fontSize: '12',
                    color: '#ffffff',
                    fontWeight: '400',
                },
            })
            seriesData.push({
                type: 'pie',
                radius: ['35', '45'],

                center: [50 * (index + 1) + '%', '30%'],
                hoverAnimation: false,
                label: {
                    normal: {
                        position: 'center'
                    },
                },
                data: [{
                        value: item,
                        name: data.text,
                        itemStyle: {
                            normal: {
                                color: data.color,
                            }
                        },
                        label: {
                            normal: {
                                show: false,
                            }
                        }
                    },
                    {
                        value: 100 - item,
                        name: '占位',
                        tooltip: {
                            show: false
                        },
                        itemStyle: {
                            normal: {
                                color: '#edf1f4',
                            }
                        },
                        label: {
                            normal: {
                                formatter: item + '',
                                textStyle: {
                                    fontSize: 36,
                                    color: data.color
                                }
                            },

                        }
                    }
                ]
            })
        })

        ////////////////////////////////////////

        let value = data.value || 0
        option = {
            /*backgroundColor: '#fff',*/
            title: titleData,
            series: seriesData
        }

        myChart.setOption(option);
        window.addEventListener('resize', function() {
            myChart.resize();
        })

        }else{
            console.log("element not found")
        }


    }

    function ceshi4() {
         var element = document.getElementById('ceshi4'); // 替换为你的元素 ID
        if(element){
              var myChart = echarts.init($("#ceshi4")[0]);
        /**
         * 图标所需数据
         */
        var data = {
            value: 20.2,
            text: '-',
            color: '#25f3e6',
            xAxis: ['设备2'],
            values: ['46'],
        }

        var seriesData = []
        var titleData = []
        data.values.forEach(function(item, index) {
            titleData.push({
                text: data.xAxis[index],
                left: 50 * (index + 1) - .5 + '%',
                top: '60%',

                textAlign: 'center',
                textStyle: {
                    fontSize: '12',
                    color: '#ffffff',
                    fontWeight: '400',
                },
            })
            seriesData.push({
                type: 'pie',
                radius: ['35', '45'],
                center: [50 * (index + 1) + '%', '30%'],
                hoverAnimation: false,
                label: {
                    normal: {
                        position: 'center'
                    },
                },
                data: [{
                        value: item,
                        name: data.text,
                        itemStyle: {
                            normal: {
                                color: data.color,
                            }
                        },
                        label: {
                            normal: {
                                show: false,
                            }
                        }
                    },
                    {
                        value: 100 - item,
                        name: '占位',
                        tooltip: {
                            show: false
                        },
                        itemStyle: {
                            normal: {
                                color: '#edf1f4',
                            }
                        },
                        label: {
                            normal: {
                                formatter: item + '',
                                textStyle: {
                                    fontSize: 36,
                                    color: data.color
                                }
                            },

                        }
                    }
                ]
            })
        })

        ////////////////////////////////////////

        let value = data.value || 0
        option = {
            /*backgroundColor: '#fff',*/
            title: titleData,
            series: seriesData
        }

        myChart.setOption(option);
        window.addEventListener('resize', function() {
            myChart.resize();
        })
        }else{
            console.log("element not found")
        }


    }

    function ceshi5()
    {
         var element = document.getElementById('ceshi5'); // 替换为你的元素 ID
        if(element){
             var myChart = echarts.init($("#ceshi5")[0]);
        /**
         * 图标所需数据
         */
        var data = {
            value: 20.2,
            text: '-',
            color: '#ffff43',
            xAxis: ['设备3'],
            values: ['76'],
        }

        var seriesData = []
        var titleData = []
        data.values.forEach(function(item, index) {
            titleData.push({
                text: data.xAxis[index],
                left: 50 * (index + 1) - .5 + '%',
                top: '60%',

                textAlign: 'center',
                textStyle: {
                    fontSize: '12',
                    color: '#ffffff',
                    fontWeight: '400',
                },
            })
            seriesData.push({
                type: 'pie',
                radius: ['35', '45'],
                center: [50 * (index + 1) + '%', '30%'],
                hoverAnimation: false,
                label: {
                    normal: {
                        position: 'center'
                    },
                },
                data: [{
                        value: item,
                        name: data.text,
                        itemStyle: {
                            normal: {
                                color: data.color,
                            }
                        },
                        label: {
                            normal: {
                                show: false,
                            }
                        }
                    },
                    {
                        value: 100 - item,
                        name: '占位',
                        tooltip: {
                            show: false
                        },
                        itemStyle: {
                            normal: {
                                color: '#edf1f4',
                            }
                        },
                        label: {
                            normal: {
                                formatter: item + '',
                                textStyle: {
                                    fontSize: 36,
                                    color: data.color
                                }
                            },

                        }
                    }
                ]
            })
        })

        ////////////////////////////////////////

        let value = data.value || 0
        option = {
            /*backgroundColor: '#fff',*/
            title: titleData,
            series: seriesData
        }

        myChart.setOption(option);
        window.addEventListener('resize', function() {
            myChart.resize();
        })

        }else{
            console.log("element5 not found")
        }


    }





    function ceshi8() {
          var element = document.getElementById('ceshi8'); // 替换为你的元素 ID
        if (element) {
        var myChart = echarts.init($("#ceshi8")[0]);

        // 获取当前时间
        var now = new Date();
        var hours = now.getHours();

        // 定义时间点
        var xAxisData = ['0点', '3点', '6点', '9点', '12点', '15点', '18点', '21点'];

        // 计算下一个时间点的起始索引
        var nextTimeIndex = Math.floor(hours / 3) + 1;
        // 根据当前的时间来调整 xAxisData
        var adjustedXAxisData;

        // 如果当前时间是 21:57，nextTimeIndex 将会是 8，所有的时间点都会被循环显示
        if (nextTimeIndex >= xAxisData.length) {
            nextTimeIndex = 0; // 如果超过了 21点，回到 0点
        }
        var soilMoistureData = [3, 2, 3, 1, 4, 3, 5, 4]; // 你的土壤湿度数据

        // 创建新的 xAxisData 数组
        adjustedXAxisData = xAxisData.slice(nextTimeIndex).concat(xAxisData.slice(0, nextTimeIndex));

        console.log(adjustedXAxisData); // 输出调整后的时间点数据

        option = {
            tooltip: {
                trigger: 'axis'
            },
            toolbox: {
                show: true,
                feature: {
                    mark: {show: true},
                    dataView: {show: true, readOnly: false},
                    magicType: {show: true, type: ['line']}, // 只保留折线图
                    restore: {show: true},
                    saveAsImage: {show: true}
                }
            },
            grid: {
                top: 'middle',
                left: '3%',
                right: '4%',
                bottom: '3%',
                containLabel: true
            },
            legend: {
                data: ['土壤湿度等级'],
                textStyle: {color: "#fff"},

            },
            xAxis: [{
                type: 'category',
                data: adjustedXAxisData,
                axisLabel: {
                    show: true,
                    textStyle: {color: "#ebf8ac"}
                },
                axisLine: {
                    lineStyle: {color: '#01FCE3'}
                },
            }],
            yAxis: [{
                type: 'value',
              
                right: '200%', // 调整为160%以移动文字更右边
                axisLabel: {
                    formatter: '{value}',
                    textStyle: {color: "#2EC7C9"},
                    padding: [0, 10, 0, 0]
                },
                axisLine: {
                    lineStyle: {color: '#01FCE3'}
                },
            }],
            series: [{
             
              
                type: 'bar', // 改为柱状图
                itemStyle: {
                    normal: {
                        color: '#FFA500', // 修改为橙色
                    }
                },
                barWidth: '50%', // 设置柱子的宽度
                data: soilMoistureData,
                itemStyle: {
                    normal: {
                        color: '#AAF487',
                        borderWidth: 2,
                    }
                },
                smooth: true,
                visualMap: {
                    min: 0,
                    max: 100,
                    inRange: {
                        color: ['#76B852', '#F9D423', '#F44336'] // 渐变色
                    }
                },
            }]
        };

        myChart.setOption(option);
        window.addEventListener('resize', function () {
            myChart.resize();
        })
        }else {
            console.log("element8 not found")
        }


    }
    
    
      

