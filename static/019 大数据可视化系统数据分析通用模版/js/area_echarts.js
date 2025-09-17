$(function () {
    map();

    function map() {
        // 基于准备好的dom，初始化echarts实例
        var myChart = echarts.init(document.getElementById('map_1'));

        // 读取JSON数据
        $.getJSON('../../../static/pig_prices2.json', function (jsonData) {
            var data = jsonData.data_list;  // 从JSON中提取data_list
            var toolTipData = jsonData.toolTipData;  // 从JSON中提取toolTipData
            var geoCoordMap = {
                "北京": [116.405285, 40.904989],
                "天津": [117.190182, 38.825596],
                "河北": [114.802461, 37.045474],
                "山西": [111.749248, 36.757014],
                "内蒙古": [111.670801, 41.918311],
                "辽宁": [123.429096, 41.796767],
                "吉林": [126.3245, 43.886841],
                "黑龙江": [126.642464, 47.756967],
                "上海": [121.472644, 31.231706],
                "江苏": [120.067413, 33.041544],
                "浙江": [120.153576, 28.287459],
                "安徽": [117.283042, 31.86119],
                "福建": [118.306239, 25.075302],
                "江西": [115.862151, 27.076493],
                "山东": [118.500923, 35.675807],
                "河南": [113.665412, 33.357975],
                "湖北": [112.298572, 30.884355],
                "湖南": [111.982279, 27.19409],
                "广东": [113.280637, 23.125178],
                "广西": [108.320004, 22.82402],
                "海南": [110.33119, 19.531971],
                "重庆": [106.504962, 29.533155],
                "四川": [102.065735, 30.659462],
                "贵州": [106.713478, 26.578343],
                "云南": [102.712251, 25.040609],
                "西藏": [89.032212, 30.660361],
                "陕西": [108.948024, 34.263161],
                "甘肃": [103.823557, 36.058039],
                "青海": [97.778916, 36.623178],
                "宁夏": [106.278179, 38.46637],
                "新疆": [85.617733, 42.792818],
                "台湾": [121.509062, 25.044332],
                "香港": [114.173355, 22.320048],
                "澳门": [113.54909, 22.198951]
            };

            var convertData = function (data) {
                var res = [];
                for (var i = 0; i < data.length; i++) {
                    var geoCoord = geoCoordMap[data[i].name];
                    if (geoCoord) {
                        res.push({
                            name: data[i].name,
                            value: geoCoord.concat(data[i].value)
                        });
                    }
                }
                return res;
            };

            option = {
                tooltip: {
                    trigger: 'item',
                    formatter: function (params) {
                        var toolTiphtml = '';
                        for (var i = 0; i < toolTipData.length; i++) {
                            if (params.name === toolTipData[i].name) {
                                toolTiphtml += toolTipData[i].name + ':<br>';
                                for (var j = 0; j < toolTipData[i].value.length; j++) {
                                    toolTiphtml += toolTipData[i].value[j].name + ': ' + toolTipData[i].value[j].value + "<br>";
                                }
                            }
                        }
                        return toolTiphtml;
                    }
                },
                geo: {
                    map: 'china',
                    label: {
                        normal: {
                            show: false // 关闭默认标签显示
                        },
                        emphasis: {
                            show: false
                        }
                    },
                    roam: true,
                    itemStyle: {
                        normal: {
                            areaColor: '#4c60ff',
                            borderColor: '#002097'
                        },
                        emphasis: {
                            areaColor: '#293fff'
                        }
                    }
                },
                series: [
                    {
                        name: '',
                        type: 'effectScatter',
                        showEffectOn: 'render',
                        rippleEffect: {
                            brushType: 'stroke'
                        },
                        coordinateSystem: 'geo',
                        data: convertData(data),
                        symbolSize: function (val) {
                            return val[2] / 30;
                        },
                        label: {
                            normal: {
                                formatter: function(params) {
                                    // 定义显示的内容，省份名称及生猪价格
                                    var price = data.find(item => item.name === params.name).value;
                                    return params.name + '\n' + price; // 在文字下方显示生猪价格
                                },
                                position: 'bottom', // 标签位置调整为底部
                                show: true
                            },
                            emphasis: {
                                show: true
                            }
                        },
                        itemStyle: {
                            normal: {
                                color: "#FFD700"
                            }
                        }
                    }
                ]
            };

            myChart.setOption(option);
            window.addEventListener("resize", function () {
                myChart.resize();
            });
        }).fail(function () {
            console.log("无法加载数据。");
        });
    }
});
