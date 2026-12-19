"""Browse by scientific question. Group order fixes the pages of the specimen book."""

GROUPS = [
    (
        "多指标与权衡",
        "Objectives & trade-offs",
        [
            ("radar", "雷达图", "Evaluation across tasks", "固定各轴量程与顺序，比较指标轮廓"),
            ("star", "星形图", "Profiles by method", "同尺度分开画，每根辐条对应一项指标"),
            ("pareto", "帕累托前沿", "Cost and quality", "保留全部候选，按两个目标的方向判优"),
            (
                "parallel",
                "平行坐标图",
                "Multi-task profiles",
                "并排比较多指标，沿同色线追踪一种方法",
            ),
            ("ternary", "三元相图", "Mixture designs", "三个非负比例之和固定，用重心坐标定位"),
            ("rose", "极坐标柱图", "Response by orientation", "按方向分组，径向长度表示数值"),
        ],
    ),
    (
        "组间对照",
        "Comparisons",
        [
            ("bar", "单系列柱图", "Ablation results", "保留零基线，每根柱单独标值"),
            ("grouped", "分组柱图", "Accuracy by regime", "同组方法并排，标出未舍入的差值"),
            (
                "horizontal",
                "水平条形图",
                "Throughput by device",
                "为较长的方法名和末端读数留出空间",
            ),
            ("lollipop", "棒棒糖图", "Relative contribution", "用细茎和端点减轻密集柱体的视觉重量"),
            ("dumbbell", "哑铃图", "Paired benchmarks", "同一任务上的两种结果由细线连接"),
            ("slope", "斜率图", "Before and after", "两端直接标值，同一对象配对连接"),
        ],
    ),
    (
        "构成与变化",
        "Parts & changes",
        [
            ("stack", "堆叠柱图", "Time per iteration", "分段标值，同时显示各组总量"),
            ("percent", "百分比堆叠图", "Error composition", "按组内分母归一化，保留组成顺序"),
            ("diverging", "正负差值图", "Change from baseline", "以零为界，区分增益与损失"),
            ("waterfall", "瀑布图", "Compute budget", "每段从上一步终点起算，核对最终合计"),
            ("tornado", "双向条形图", "Sensitivity to shifts", "以同一参照点对照两个方向的效应量"),
            ("bullet", "子弹图", "Performance vs. target", "在同一标尺上比较实际值和目标值"),
        ],
    ),
    (
        "曲线与轨迹",
        "Curves & trajectories",
        [
            ("line", "多系列折线图", "Performance over time", "在真实采样点放标记，末端标值"),
            ("step", "阶梯曲线", "Best score so far", "变化从观测时刻开始，保持到下次更新"),
            ("band", "区间带折线图", "Accuracy by budget", "上下界按相同横坐标反向闭合"),
            (
                "errorbar",
                "带误差棒折线图",
                "Sensitivity by setting",
                "逐点核对误差两端，允许非对称区间",
            ),
            ("loglog", "双对数曲线", "Scaling behavior", "两轴均为正值，刻度按倍率递增"),
            ("area", "堆叠面积图", "Memory by component", "同一位置各层相加等于总量"),
        ],
    ),
    (
        "样本与分布",
        "Samples & distributions",
        [
            ("box", "箱线图", "Distribution by cohort", "标示中位数与四分位距，离群值单列"),
            ("violin", "小提琴图", "Density by cohort", "各组共享带宽和密度宽度标尺"),
            ("strip", "条带散点图", "Individual outcomes", "沿类别轴错开，数值轴严格保留"),
            ("swarm", "蜂群图", "Sample concentration", "只调整类别内位置来避免点重叠"),
            ("raincloud", "雨云图", "Samples and density", "同源半密度、箱体和样本点组合"),
            ("ridge", "山脊图", "Overlapping distributions", "共用横轴和密度比例，比较多个组"),
        ],
    ),
    (
        "频率与累计",
        "Frequency & accumulation",
        [
            ("histogram", "直方图", "Latency distribution", "显式给出箱边界和末箱包含规则"),
            (
                "ecdf",
                "经验累计分布",
                "Cumulative probability",
                "相同观测合并跳跃，按右连续定义绘制",
            ),
            ("density", "核密度曲线", "Estimated density", "同一核与带宽，注明显示范围"),
            ("survival", "生存曲线", "Time to event", "按风险集计算，单独标出删失时间"),
            ("qq", "正态分位数图", "Normal quantile check", "按次序统计量对照理论分位数"),
            (
                "pareto-count",
                "频数帕累托图",
                "Sources of error",
                "按频数降序排列，另轴显示累计占比",
            ),
        ],
    ),
    (
        "关联与误差",
        "Relations & diagnostics",
        [
            ("scatter", "分组散点图", "Accuracy and robustness", "用形状和颜色同时区分组别"),
            ("bubble", "气泡图", "Cost, quality and scale", "第三变量映射到面积，提供大小图例"),
            (
                "regression",
                "拟合散点图",
                "Linear association",
                "在观测范围内画拟合线，注明拟合口径",
            ),
            ("residual", "残差图", "Residuals vs. fitted", "检查零线两侧的偏差及异方差"),
            (
                "agreement",
                "一致性分析图",
                "Bland–Altman agreement",
                "逐对求均值和差值，标出一致性界限",
            ),
            (
                "marginal",
                "边际分布散点图",
                "Joint and marginal counts",
                "联合坐标与两侧分箱共享相同样本",
            ),
        ],
    ),
    (
        "矩阵与网格",
        "Matrices & grids",
        [
            ("heatmap", "数值热图", "Response surface", "每格给出原值，整图使用固定色域"),
            (
                "correlation",
                "三角相关矩阵",
                "Pairwise correlation",
                "以零为色标中心，注明相关系数定义",
            ),
            ("confusion", "混淆矩阵", "Classification counts", "标清真实与预测方向，保留计数"),
            ("dot-matrix", "气泡矩阵", "Method by task", "位置表示类别，圆面积表示非负数值"),
            ("attention", "注意力矩阵", "Attention weights", "标明行列含义并校验每行归一化"),
            ("bin2d", "二维直方图", "Joint frequency", "横纵均按边界分箱，格中记录频数"),
        ],
    ),
    (
        "分类与决策",
        "Classification & decisions",
        [
            ("roc", "ROC 曲线", "Receiver operating curve", "按同分阈值成组更新，画随机参照"),
            (
                "precision-recall",
                "精确率召回率曲线",
                "Precision and recall",
                "阶梯面积按召回增量加权，区分 AP 与 AUC",
            ),
            ("threshold", "阈值曲线", "Decision thresholds", "用同一阈值规则计算各项指标"),
            (
                "reliability",
                "可靠性图",
                "Probability calibration",
                "横轴为箱内平均预测值，标出样本量",
            ),
            ("gains", "累计增益曲线", "Cumulative gains", "按预测分数排序，累计捕获正例"),
            (
                "selective",
                "风险覆盖率曲线",
                "Selective prediction",
                "按置信度保留样本，计算已保留样本风险",
            ),
        ],
    ),
    (
        "估计与不确定性",
        "Estimates & uncertainty",
        [
            ("forest", "森林图", "Effects by subgroup", "效应差与区间两端共用零参照线"),
            ("ratio", "比值森林图", "Relative effects", "使用对数轴，比值的无效应参照为一"),
            ("range", "区间图", "Operating windows", "分别标注每一组的上下端点"),
            ("fan", "分位数扇形图", "Forecast quantiles", "多层区间由外到内，中位线置于最上层"),
            ("coverage", "区间覆盖图", "Interval coverage", "逐例核对真实值是否落在闭区间内"),
            ("funnel", "漏斗图", "Estimate and uncertainty", "横轴为估计值，标准误向下增大"),
        ],
    ),
    (
        "比例与集合",
        "Composition & sets",
        [
            ("donut", "环形图", "Budget allocation", "少量互斥类别，标明分母与各项比例"),
            ("waffle", "百格图", "Outcome shares", "每格一个百分点，示例只接收整数比例"),
            ("treemap", "矩形树图", "Storage footprint", "矩形面积编码分量，列出每块读数"),
            ("mosaic", "马赛克图", "Condition and outcome", "组宽按样本数，组内高度按条件比例"),
            ("flow", "桑基流图", "Transitions across stages", "流带宽度编码数量，核对两端流量守恒"),
            ("upset", "集合交集图", "Set intersections", "实点与连线标识精确交集，柱高为计数"),
        ],
    ),
    (
        "实验与资源",
        "Experiments & resources",
        [
            ("bump", "排名变化图", "Rank across tasks", "纵轴从第一名向下排，同名次保持并列"),
            ("gantt", "阶段时间图", "Execution timeline", "按真实起止时间画区间，允许并行"),
            ("seeds", "跨种子轨迹图", "Runs and their mean", "保留每次运行和逐点等权均值"),
            ("facets", "小多图", "Trends across subsets", "多个子图共用数值范围和横轴"),
            (
                "profile",
                "性能剖面图",
                "Solver performance profiles",
                "按每任务最小耗时求比，累计达标任务",
            ),
            ("win-loss", "胜平负对照图", "Paired outcomes", "同一对象一一配对，平局独立计数"),
        ],
    ),
]
INDEX = {
    key: (group, name, title, advice)
    for group, (_, _, entries) in enumerate(GROUPS)
    for key, name, title, advice in entries
}
